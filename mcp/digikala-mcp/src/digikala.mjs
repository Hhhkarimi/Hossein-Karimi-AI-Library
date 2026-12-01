import { setTimeout as sleep } from 'node:timers/promises';
import { DigikalaError, schemaChanged } from './errors.mjs';
import { integerOrNull, normalizeReview, textOrNull } from './reviews.mjs';
import { productFromId } from './links.mjs';

const origin = 'https://api.digikala.com';
const reviewSort = { newest: 'newest', most_helpful: 'likes', buyers_first: 'buyers' };
const transientStatuses = new Set([408, 500, 502, 503, 504]);
const maxBodyBytes = 4 * 1024 * 1024;

function upstreamError(status) {
  const details = { upstreamStatus: status, retryable: transientStatuses.has(status) || status === 429 };
  if (status === 404) return new DigikalaError('NOT_FOUND', 'Digikala did not find this product or listing.', details);
  if (status === 429) return new DigikalaError('RATE_LIMITED', 'Digikala is rate limiting requests. Try again later.', details);
  if (status === 401 || status === 403) {
    return new DigikalaError('UPSTREAM_DENIED', 'Digikala did not permit access from this connection.', details);
  }
  return new DigikalaError('UPSTREAM_HTTP_ERROR', `Digikala returned HTTP ${status}.`, details);
}

async function readJson(response) {
  if (!response.headers.get('content-type')?.toLowerCase().includes('application/json') || !response.body) {
    await response.body?.cancel();
    throw schemaChanged('JSON response');
  }
  const reader = response.body.getReader();
  const chunks = [];
  let bytes = 0;
  try {
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      bytes += value.byteLength;
      if (bytes > maxBodyBytes) {
        await reader.cancel();
        throw new DigikalaError('UPSTREAM_RESPONSE_TOO_LARGE', 'Digikala response exceeded 4 MiB.');
      }
      chunks.push(value);
    }
  } finally {
    reader.releaseLock();
  }
  try {
    return JSON.parse(Buffer.concat(chunks).toString('utf8'));
  } catch {
    throw schemaChanged('JSON response');
  }
}

function readPage(data, itemKey, page, normalize) {
  const total = integerOrNull(data?.pager?.total_items);
  const pages = integerOrNull(data?.pager?.total_pages);
  const current = integerOrNull(data?.pager?.current_page);
  if (!Array.isArray(data?.[itemKey]) || total === null || pages === null || current === null) {
    throw schemaChanged(itemKey + ' pagination');
  }
  if (page > pages) return { items: [], total, pages };
  if (current !== page || (total > 0 && data[itemKey].length === 0)) throw schemaChanged(itemKey + ' page position');
  return { items: data[itemKey].map(normalize), total, pages };
}

function normalizeProduct(raw) {
  const id = integerOrNull(raw?.id);
  if (!id) throw schemaChanged('listing product ID');
  const rial = integerOrNull(raw.default_variant?.price?.selling_price);
  const rating = raw.rating?.rate;
  return {
    ...productFromId(id),
    title: textOrNull(raw.title_fa) ?? textOrNull(raw.title_en),
    brand: textOrNull(raw.data_layer?.brand),
    price_toman: rial == null || rial === 0 ? null : rial / 10,
    listing_status: textOrNull(raw.status),
    rating: typeof rating === 'number' && rating > 0 && rating <= 100 ? Math.round(rating * 5) / 100 : null,
    rating_count: integerOrNull(raw.rating?.count),
  };
}

export class DigikalaClient {
  #active = 0;
  #queue = [];
  #nextStart = 0;
  #rateLimitedUntil = 0;

  constructor({ fetchImpl = globalThis.fetch, timeoutMs = 8500, spacingMs = 150 } = {}) {
    this.fetchImpl = fetchImpl;
    this.timeoutMs = timeoutMs;
    this.spacingMs = spacingMs;
  }

  async #withSlot(task) {
    if (this.#active >= 3) {
      if (this.#queue.length >= 24) throw new DigikalaError('BUSY', 'The request queue is full. Try again shortly.', { retryable: true });
      await new Promise((resolve) => this.#queue.push(resolve));
    } else {
      this.#active++;
    }
    try {
      const start = Math.max(Date.now(), this.#nextStart);
      this.#nextStart = start + this.spacingMs;
      if (start > Date.now()) await sleep(start - Date.now());
      if (Date.now() < this.#rateLimitedUntil) throw upstreamError(429);
      return await task();
    } finally {
      const next = this.#queue.shift();
      if (next) next();
      else this.#active--;
    }
  }

  async #get(path, params) {
    const url = new URL(path, origin);
    url.search = params.toString();
    for (let attempt = 0; ; attempt++) {
      try {
        return await this.#withSlot(async () => {
          const response = await this.fetchImpl(url, {
            headers: { accept: 'application/json', 'user-agent': 'DigikalaReviewsMCP/0.1' },
            redirect: 'manual',
            signal: AbortSignal.timeout(this.timeoutMs),
          });
          if (!response.ok) {
            if (response.status === 429) {
              const retryAfter = response.headers.get('retry-after');
              const delayMs = retryAfter && /^\d+$/.test(retryAfter)
                ? Number(retryAfter) * 1000 : Date.parse(retryAfter ?? '') - Date.now();
              this.#rateLimitedUntil = Date.now() + Math.max(1000, Number.isNaN(delayMs) ? 30_000 : delayMs);
            }
            await response.body?.cancel();
            throw upstreamError(response.status);
          }
          const result = await readJson(response);
          if (result?.status !== 200 || !result.data || typeof result.data !== 'object') {
            throw schemaChanged('API envelope');
          }
          return result.data;
        });
      } catch (error) {
        const failure = error instanceof DigikalaError ? error :
          new DigikalaError('UPSTREAM_UNREACHABLE', 'Unable to reach Digikala or the request timed out.', { retryable: true });
        if (attempt || !(failure.code === 'UPSTREAM_UNREACHABLE' || transientStatuses.has(failure.upstreamStatus))) throw failure;
        await sleep(350);
      }
    }
  }

  async reviews(productId, page, sort) {
    const params = new URLSearchParams({ page: String(page), sort: reviewSort[sort] });
    const data = await this.#get(`/v1/product/${productId}/comments/`, params);
    return readPage(data, 'comments', page, (raw) => normalizeReview(raw, productId));
  }

  async listing(source, page) {
    const path = '/discovery/api/v1/' + (source.category ? 'categories/' + source.category : 'search');
    const params = new URLSearchParams(source.filters);
    params.set('page', String(page));
    const data = await this.#get(path, params);
    if (source.category && data.category?.code !== source.category) throw schemaChanged('requested category');
    return {
      ...readPage(data, 'products', page, normalizeProduct),
      category: data.category ? {
        code: data.category.code,
        title: textOrNull(data.category.title_fa),
      } : null,
    };
  }
}
