import { DigikalaError, invalid } from './errors.mjs';
import { listingLink, productLink } from './links.mjs';
import { matchesReview, normalizePersian, queryKey, summarizeReviews } from './reviews.mjs';

function reviewSettings(args) {
  const settings = {
    sort: args.sort ?? 'newest',
    verified_only: args.verified_only ?? false,
    min_rating: args.min_rating ?? null,
    max_rating: args.max_rating ?? null,
    keyword: args.keyword ? normalizePersian(args.keyword) : null,
  };
  if (settings.min_rating !== null && settings.max_rating !== null && settings.min_rating > settings.max_rating) {
    throw invalid('Minimum review rating cannot exceed maximum review rating.');
  }
  if (args.keyword && !settings.keyword) throw invalid('Provide a searchable review keyword.');
  return settings;
}

function position(cursor, key, initialPage, kind) {
  if (cursor && (cursor.key !== key || cursor.page < initialPage)) {
    throw invalid(`Reuse the returned ${kind} cursor with the same source and filters.`);
  }
  return cursor ?? { key, page: initialPage, offset: 0 };
}

function verifyOffset(offset, length, kind) {
  if (offset > 0 && offset >= length) {
    throw new DigikalaError('STALE_CURSOR', `The live ${kind} page has changed. Restart this sample without its cursor.`);
  }
}

export class ReviewService {
  constructor(client, { now = () => new Date() } = {}) {
    this.client = client;
    this.now = now;
  }

  async #reviewSample(product, settings, { limit, page_budget, page, cursor }) {
    const key = queryKey('reviews', product.product_id, settings);
    const start = position(cursor, key, page, 'review');
    let currentPage = start.page;
    let offset = start.offset;
    let pagesFetched = 0;
    let scanned = 0;
    let total = 0;
    let pages = 0;
    const reviews = [];
    const seen = new Set();
    do {
      const result = await this.client.reviews(product.product_id, currentPage, settings.sort);
      pagesFetched++;
      ({ total, pages } = result);
      verifyOffset(offset, result.items.length, 'review');
      while (offset < result.items.length && reviews.length < limit) {
        const review = result.items[offset++];
        scanned++;
        if (seen.has(review.review_id) || !matchesReview(review, settings)) continue;
        seen.add(review.review_id);
        reviews.push(review);
      }
      if (offset >= result.items.length) {
        currentPage++;
        offset = 0;
      }
    } while (currentPage <= pages && pagesFetched < page_budget && reviews.length < limit);
    const next = currentPage <= pages ? { key, page: currentPage, offset } : null;
    return {
      ...product,
      source_total_reviews: total,
      scanned_reviews: scanned,
      pages_fetched: pagesFetched,
      stop_reason: !next ? 'source_end' : reviews.length >= limit ? 'review_limit' : 'page_budget',
      next_cursor: next,
      sample: summarizeReviews(reviews),
      reviews,
    };
  }

  async productReviews(args) {
    const product = productLink(args.product);
    const settings = reviewSettings(args);
    const result = await this.#reviewSample(product, settings, {
      limit: args.limit ?? 12, page_budget: args.page_budget ?? 2, page: args.page ?? 1, cursor: args.cursor,
    });
    return { kind: 'product_reviews', fetched_at: this.now().toISOString(), review_filters: settings, ...result };
  }

  async #list(source, { cursor, product_limit }) {
    const key = queryKey('listing', source.source_url, null);
    const start = position(cursor, key, source.startPage, 'listing');
    const result = await this.client.listing(source, start.page);
    verifyOffset(start.offset, result.items.length, 'listing');
    const products = result.items.slice(start.offset, start.offset + product_limit);
    const nextOffset = start.offset + products.length;
    const next = nextOffset < result.items.length ? { key, page: start.page, offset: nextOffset }
      : start.page < result.pages ? { key, page: start.page + 1, offset: 0 } : null;
    return {
      source_url: source.source_url,
      category: result.category,
      forwarded_filter_params: Object.fromEntries(source.filters),
      listing_page: start.page,
      source_product_total: result.total,
      source_total_pages: result.pages,
      next_listing_cursor: next,
      products,
    };
  }

  async listProducts(args) {
    const result = await this.#list(listingLink(args.listing_url), {
      cursor: args.listing_cursor, product_limit: args.product_limit ?? 12,
    });
    return { kind: 'listing_products', fetched_at: this.now().toISOString(), ...result };
  }

  async #sampleProducts(products, settings, options) {
    const results = await Promise.all(products.map(async (product) => {
      try {
        return { status: 'ok', ...await this.#reviewSample(product, settings, options) };
      } catch (error) {
        if (!(error instanceof DigikalaError)) throw error;
        return { ...product, status: 'error', error: error.toJSON() };
      }
    }));
    const successful = results.filter((result) => result.status === 'ok');
    return {
      product_count: results.length,
      completed_product_count: successful.length,
      failed_product_count: results.length - successful.length,
      sample: summarizeReviews(successful.flatMap((result) => result.reviews)),
      products: results,
    };
  }

  async listingReviews(args) {
    const source = listingLink(args.listing_url);
    const settings = reviewSettings(args);
    const listing = await this.#list(source, {
      cursor: args.listing_cursor, product_limit: args.product_limit ?? 4,
    });
    const sampled = await this.#sampleProducts(listing.products, settings, {
      limit: args.reviews_per_product ?? 8, page_budget: args.pages_per_product ?? 1, page: 1,
    });
    return {
      kind: 'listing_reviews',
      fetched_at: this.now().toISOString(),
      review_filters: settings,
      ...listing,
      ...sampled,
    };
  }

  async compare(args) {
    const products = [...new Map(args.products.map((input) => {
      const item = productLink(input);
      return [item.product_id, item];
    })).values()];
    if (products.length < 2) throw invalid('Provide at least two distinct product links or IDs.');
    const settings = reviewSettings(args);
    const sampled = await this.#sampleProducts(products, settings, {
      limit: args.reviews_per_product ?? 12, page_budget: args.pages_per_product ?? 2, page: 1,
    });
    return { kind: 'review_comparison', fetched_at: this.now().toISOString(), review_filters: settings, ...sampled };
  }
}
