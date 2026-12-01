import assert from 'node:assert/strict';
import { mkdtemp, readFile, rmdir, unlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { Client } from '@modelcontextprotocol/sdk/client/index.js';
import { InMemoryTransport } from '@modelcontextprotocol/sdk/inMemory.js';
import { ReviewExporter } from '../src/exports.mjs';
import { createServer } from '../src/server.mjs';

const directory = await mkdtemp(join(tmpdir(), 'digikala-live-'));
const files = [];
const server = createServer({ exporter: new ReviewExporter(directory) });
const client = new Client({ name: 'digikala-live-check', version: '0.1.0' });
const [clientSide, serverSide] = InMemoryTransport.createLinkedPair();

async function call(name, args) {
  const result = await client.callTool({ name, arguments: args });
  assert.notEqual(result.isError, true, result.content[0]?.text);
  return result.structuredContent;
}

try {
  await server.connect(serverSide);
  await client.connect(clientSide);
  const product = 'https://www.digikala.com/product/dkp-20109389/';
  const listing_url = 'https://www.digikala.com/search/category-mobile-phone/?brands%5B0%5D=18&has_selling_stock=1&sort=7';
  const review = await call('product_reviews', { product, limit: 2 });
  assert.equal(review.reviews.length, 2);
  assert.equal(review.product_id, 20109389);
  assert.ok(review.reviews.some((row) => row.body));
  const resumed = await call('product_reviews', { product, limit: 2, cursor: review.next_cursor });
  assert.ok(resumed.reviews.every((row) => !review.reviews.some((previous) => previous.review_id === row.review_id)));

  const list = await call('list_products', { listing_url, product_limit: 2 });
  assert.equal(list.category.code, 'mobile-phone');
  assert.equal(list.products.length, 2);
  assert.ok(list.products.every((row) => row.brand === 'سامسونگ' && row.listing_status === 'marketable'));

  const price = await call('list_products', {
    listing_url: 'https://www.digikala.com/search/category-mobile-phone/?price%5Bmin%5D=100000000&price%5Bmax%5D=2000000000&has_selling_stock=1&sort=20',
    product_limit: 2,
  });
  assert.ok(price.products.length > 0);
  assert.ok(price.products.every((row) => row.price_toman >= 10_000_000 && row.price_toman <= 200_000_000));

  const category = await call('listing_reviews', { listing_url, product_limit: 2, reviews_per_product: 2 });
  assert.equal(category.completed_product_count, 2);
  assert.equal(category.sample.review_count, 4);
  const comparison = await call('compare_reviews', {
    products: list.products.map((row) => row.product_url), reviews_per_product: 1,
  });
  assert.equal(comparison.sample.review_count, 2);

  for (const format of ['csv', 'json']) {
    const result = await call('export_reviews', {
      format, source: { type: 'listing', listing_url, product_limit: 1, reviews_per_product: 2 },
    });
    files.push(result.file);
    assert.equal(result.row_count, 2);
    const body = await readFile(result.file, 'utf8');
    if (format === 'json') assert.equal(JSON.parse(body).products[0].reviews.length, 2);
    else assert.ok(body.startsWith('\uFEFFproduct_id,'));
  }
  console.log(`Live OK: ${review.reviews.length + resumed.reviews.length} single-product reviews across two calls; ${category.sample.review_count} listing reviews from ${category.completed_product_count} products; comparison and both exports.`);
} finally {
  await client.close();
  await server.close();
  await Promise.all(files.map((file) => unlink(file)));
  await rmdir(directory);
}
