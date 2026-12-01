import assert from 'node:assert/strict';
import { mkdtemp, readFile, rmdir, unlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { PassThrough } from 'node:stream';
import test from 'node:test';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { InMemoryTransport } from '@modelcontextprotocol/sdk/inMemory.js';
import { ReadBuffer, serializeMessage } from '@modelcontextprotocol/sdk/shared/stdio.js';
import { DigikalaClient } from '../src/digikala.mjs';
import { ReviewExporter } from '../src/exports.mjs';
import { listingLink, productLink } from '../src/links.mjs';
import { createServer } from '../src/server.mjs';
import { connectStdio } from '../src/stdio.mjs';

const listingUrl = 'https://www.digikala.com/search/category-mobile-phone/?brands[]=18&brands[]=1662' +
  '&has_selling_stock=1&sort=7&price%5Bmin%5D=1000000&utm_source=test';

function envelope(items, key, page, total, pages, extra = {}) {
  return Response.json({ status: 200, data: {
    [key]: items, pager: { current_page: page, total_items: total, total_pages: pages }, ...extra,
  } });
}

function mockUpstream() {
  const requests = [];
  const fetchImpl = async (url, request) => {
    requests.push({ url, request });
    const page = Number(url.searchParams.get('page'));
    if (url.pathname === '/discovery/api/v1/categories/mobile-phone') {
      return envelope(page > 2 ? [] : (page === 1 ? [123, 456] : [789]).map((id) => ({
        id, title_fa: 'کالای آزمایشی', status: 'marketable', data_layer: { brand: 'برند آزمایشی' },
        default_variant: { price: { selling_price: 123450 } }, rating: { rate: 87.6, count: 10 },
      })), 'products', Math.min(2, page), 3, 2, { category: { code: 'mobile-phone', title_fa: 'گوشی موبایل' } });
    }
    if (url.pathname.includes('/456/')) return Response.json({}, { status: 404 });
    const rows = [
      { id: 1, title: 'جعبه', body: 'کیفیت خوب', rate: 2, is_buyer: false },
      { id: 2, title: 'ارسال', body: 'كيفيت باتري خوب است', rate: 4, is_buyer: true, user_name: 'PRIVATE_SENTINEL' },
      { id: 3, title: 'رنگ', body: 'کیفیت رنگ خوب است', rate: 5, is_buyer: true },
      { id: 4, title: 'آزمایش', body: '=1+2\nادامهٔ «دیدگاه»، "خط دوم"', rate: null, is_buyer: true },
    ];
    const sliced = page === 1 ? rows.slice(0, 3) : rows.slice(3);
    return envelope(sliced, 'comments', Math.min(2, page), rows.length, 2);
  };
  return { client: new DigikalaClient({ fetchImpl, spacingMs: 0 }), requests };
}

async function connect(t, dependencies) {
  const server = createServer(dependencies);
  const [clientTransport, serverTransport] = InMemoryTransport.createLinkedPair();
  const client = new Client({ name: 'integration-test', version: '1.0.0' });
  await server.connect(serverTransport);
  await client.connect(clientTransport);
  t.after(() => client.close());
  t.after(() => server.close());
  return client;
}

async function call(client, name, args) {
  const response = await client.callTool({ name, arguments: args });
  assert.notEqual(response.isError, true, response.content[0]?.text);
  assert.deepEqual(JSON.parse(response.content[0].text), response.structuredContent);
  return response.structuredContent;
}

test('validates product and listing URLs, normalizes indexed query values and rejects unknown filters', () => {
  assert.equal(productLink('dkp-۱۲۳').product_id, 123);
  assert.equal(productLink('https://digikala.com/product/dkp-123/نام/#comments').product_id, 123);
  assert.throws(() => productLink('https://www.digikala.com@other.example/product/dkp-123/'), { code: 'INVALID_INPUT' });
  assert.throws(() => productLink('https://www.digikala.com:444/product/dkp-123/'), { code: 'INVALID_INPUT' });
  assert.throws(() => listingLink(listingUrl + '&unknown_filter=1'), { code: 'INVALID_INPUT' });
  assert.throws(() => listingLink('https://www.digikala.com/search/#brands=18'), { code: 'INVALID_INPUT' });
  const source = listingLink(listingUrl + '&page=۲&attributes%5B2251%5D%5B%5D=17');
  assert.equal(source.startPage, 2);
  assert.equal(source.filters.get('brands[0]'), '18');
  assert.equal(source.filters.get('brands[1]'), '1662');
  assert.equal(source.filters.get('attribute_2251[0]'), '17');
  assert.equal(source.filters.has('utm_source'), false);
  assert.equal(source.filters.has('page'), false);
});

test('MCP returns full review fields, normalized keyword matches, and exact in-page continuation', async (t) => {
  const mock = mockUpstream();
  const client = await connect(t, mock);
  const args = { product: '123', keyword: 'کیفیت', verified_only: true, limit: 1 };
  const a = await call(client, 'product_reviews', args);
  assert.equal(a.reviews[0].review_id, 2);
  assert.equal(a.reviews[0].body, 'كيفيت باتري خوب است');
  assert.equal(JSON.stringify(a).includes('PRIVATE_SENTINEL'), false);
  assert.equal(a.scanned_reviews, 2);
  assert.equal(a.next_cursor.offset, 2);
  const b = await call(client, 'product_reviews', { ...args, cursor: a.next_cursor, limit: 2 });
  assert.deepEqual(b.reviews.map((review) => review.review_id), [3]);
  assert.equal(b.next_cursor, null);
  assert.equal(b.source_total_reviews, 4);
  const mismatch = await client.callTool({ name: 'product_reviews', arguments: { ...args, min_rating: 5, cursor: a.next_cursor } });
  assert.equal(mismatch.isError, true);
  assert.equal(mismatch.structuredContent.error.code, 'INVALID_INPUT');
});

test('MCP preserves listing filters, resumes product position and keeps partial errors visible', async (t) => {
  const mock = mockUpstream();
  const client = await connect(t, mock);
  const a = await call(client, 'listing_reviews', { listing_url: listingUrl, product_limit: 1, reviews_per_product: 2 });
  assert.equal(a.products[0].product_id, 123);
  assert.equal(a.products[0].price_toman, 12345);
  assert.equal(a.products[0].rating, 4.38);
  assert.equal(a.completed_product_count, 1);
  assert.equal(a.sample.review_count, 2);
  assert.equal(mock.requests[0].url.searchParams.get('price[min]'), '1000000');
  assert.equal(mock.requests[0].url.searchParams.get('brands[1]'), '1662');
  const b = await call(client, 'listing_reviews', { listing_url: listingUrl, listing_cursor: a.next_listing_cursor });
  assert.equal(b.products[0].product_id, 456);
  assert.equal(b.products[0].error.code, 'NOT_FOUND');
  assert.equal(b.failed_product_count, 1);
  assert.equal(b.next_listing_cursor.page, 2);
  const c = await call(client, 'list_products', { listing_url: listingUrl, listing_cursor: b.next_listing_cursor });
  assert.equal(c.products[0].product_id, 789);
  assert.equal(c.next_listing_cursor, null);
});

test('returns review page budget and no duplicate rows when the upstream clamps a page', async (t) => {
  const client = await connect(t, mockUpstream());
  const first = await call(client, 'product_reviews', { product: '123', page_budget: 1, keyword: 'آزمایش' });
  assert.equal(first.stop_reason, 'page_budget');
  assert.equal(first.next_cursor.page, 2);
  const pastEnd = await call(client, 'product_reviews', { product: '123', page: 3 });
  assert.deepEqual(pastEnd.reviews, []);
  assert.equal(pastEnd.next_cursor, null);
});

test('comparison validates distinct products and represents unavailable products', async (t) => {
  const client = await connect(t, mockUpstream());
  const a = await call(client, 'compare_reviews', { products: ['123', 'dkp-456'], max_rating: 2 });
  assert.equal(a.sample.review_count, 1);
  assert.equal(a.sample.average_rating, 2);
  assert.equal(a.failed_product_count, 1);
  const b = await client.callTool({ name: 'compare_reviews', arguments: { products: ['123', 'dkp-123'] } });
  assert.equal(b.isError, true);
});

test('writes UTF-8-BOM CSV and JSON with matching coverage', async (t) => {
  const dir = await mkdtemp(join(tmpdir(), 'digikala-test-'));
  const files = [];
  t.after(async () => {
    await Promise.all(files.map((file) => unlink(file)));
    await rmdir(dir);
  });
  const client = await connect(t, { ...mockUpstream(), exporter: new ReviewExporter(dir) });
  const source = { type: 'product', product: '123', page: 2 };
  const csv = await call(client, 'export_reviews', { format: 'csv', source });
  files.push(csv.file);
  const csvBody = await readFile(csv.file, 'utf8');
  assert.ok(csvBody.startsWith('\uFEFFproduct_id,'));
  assert.ok(csvBody.includes(`"'=1+2\nادامهٔ «دیدگاه»، ""خط دوم"""`));
  assert.equal(csv.row_count, 1);
  const json = await call(client, 'export_reviews', { format: 'json', source });
  files.push(json.file);
  const jsonBody = JSON.parse(await readFile(json.file, 'utf8'));
  assert.equal(jsonBody.reviews[0].body, '=1+2\nادامهٔ «دیدگاه»، "خط دوم"');
  assert.equal(jsonBody.sample.review_count, json.row_count);
});

test('reports rate limits without retry and rejects upstream redirects', async () => {
  let requests = 0;
  const rateLimited = new DigikalaClient({ spacingMs: 0, fetchImpl: async () => {
    requests++;
    return Response.json({}, { status: 429, headers: { 'Retry-After': '60' } });
  } });
  await assert.rejects(rateLimited.reviews(123, 1, 'newest'), { code: 'RATE_LIMITED' });
  await assert.rejects(rateLimited.reviews(123, 1, 'newest'), { code: 'RATE_LIMITED' });
  assert.equal(requests, 1);
  const redirected = new DigikalaClient({ spacingMs: 0, fetchImpl: async (url, options) => {
    assert.equal(url.origin, 'https://api.digikala.com');
    assert.equal(options.redirect, 'manual');
    return new Response(null, { status: 302, headers: { Location: 'https://example.com' } });
  } });
  await assert.rejects(redirected.reviews(123, 1, 'newest'), { upstreamStatus: 302 });
});

test('discovers the five tools over the real stdio entry point', async (t) => {
  const stdin = new PassThrough();
  const stdout = new PassThrough();
  const buffer = new ReadBuffer();
  const client = new Client({ name: 'stdio-test', version: '1.0.0' });
  const server = await connectStdio({ stdin, stdout, dependencies: mockUpstream() });
  const transport = {
    async start() {
      stdout.on('data', (data) => {
        buffer.append(data);
        for (let message; (message = buffer.readMessage()) !== null;) this.onmessage(message);
      });
    },
    async send(message) { stdin.write(serializeMessage(message)); },
    async close() { stdout.removeAllListeners('data'); },
  };
  t.after(() => client.close());
  t.after(() => server.close());
  await client.connect(transport);
  const { tools } = await client.listTools();
  assert.deepEqual(tools.map((tool) => tool.name).sort(),
    ['compare_reviews', 'export_reviews', 'list_products', 'listing_reviews', 'product_reviews']);
  assert.ok(tools.every((tool) => tool.inputSchema && tool.outputSchema));
  const result = await call(client, 'product_reviews', { product: '123', limit: 1 });
  assert.equal(result.reviews[0].review_id, 1);
});
