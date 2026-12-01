import { invalid } from './errors.mjs';
import { asciiDigits } from './reviews.mjs';

const website = 'https://www.digikala.com';
const slug = '[a-z0-9][a-z0-9-]{0,89}';
const listingPath = new RegExp(`^/search/(?:(?:category-|c/)(${slug})/)?$`);
const tracking = /^(?:utm_[a-z0-9_]+|gclid|fbclid|ref|referrer|source|_ga)$/i;
const singleFilter = /^(?:sort|q|has_selling_stock|has_ready_to_shipment|only_fresh|has_ship_by_seller|has_offline_shop_stock|price\[(?:0|1|min|max)\])$/;
const listFilter = /^(brands|color_palettes|categories|attributes\[\d{1,9}\]|attribute_\d{1,9})\[(\d{0,3})\]$/;
const listingSorts = new Set([1, 4, 7, 20, 21, 22, 23, 24, 25, 26]);

function digikalaUrl(input) {
  const value = input.trim();
  if (value.length > 4096 || /[\x00-\x1f\x7f\\]/u.test(value)) throw invalid('Malformed Digikala URL.');
  let url;
  try {
    url = new URL(value);
  } catch {
    throw invalid('Use a complete https://www.digikala.com/ link.');
  }
  if (url.protocol !== 'https:' || !['www.digikala.com', 'digikala.com'].includes(url.hostname) ||
      url.username || url.password || url.port) {
    throw invalid('Use an HTTPS link on www.digikala.com or digikala.com.');
  }
  return url;
}

function positiveInteger(value, name) {
  if (!/^\d{1,12}$/.test(value) || Number(value) < 1) throw invalid(`${name} must be a positive integer.`);
  return Number(value);
}

export function productLink(input) {
  const value = asciiDigits(input.trim());
  const match = /^(?:dkp-)?(\d{1,12})$/i.exec(value);
  if (match) return productFromId(positiveInteger(match[1], 'Product ID'));
  const url = digikalaUrl(input);
  const parts = /^\/product\/dkp-(\d{1,12})(?:\/[^/]+)?\/?$/i.exec(url.pathname);
  if (!parts) throw invalid('Use a Digikala product link of the form /product/dkp-123/ or a product ID.');
  return productFromId(positiveInteger(parts[1], 'Product ID'));
}

export function productFromId(productId) {
  return { product_id: productId, product_url: `${website}/product/dkp-${productId}/` };
}

export function listingLink(input) {
  const url = digikalaUrl(input);
  const pathname = url.pathname.endsWith('/') ? url.pathname : url.pathname + '/';
  const match = listingPath.exec(pathname);
  if (!match) throw invalid('Use a Digikala /search/ or /search/category-<slug>/ listing link.');
  if (url.hash.length > 1) throw invalid('Copy the listing URL with its filters in the query string.');
  const category = match[1] ?? null;
  const filters = new URLSearchParams();
  const arrayIndexes = new Map();
  let startPage = 1;
  let foundPage = false;
  if (url.searchParams.size > 48) throw invalid('Listing links may contain up to 48 query parameters.');
  for (const [key, raw] of url.searchParams) {
    if (tracking.test(key)) continue;
    if (raw.length > 250 || /[\x00-\x1f\x7f]/u.test(raw)) throw invalid('Invalid listing filter value.');
    if (key === 'page') {
      if (foundPage) throw invalid('Listing link repeats the page parameter.');
      foundPage = true;
      startPage = positiveInteger(asciiDigits(raw), 'Listing page');
      if (startPage > 1000) throw invalid('Listing page must be at most 1000.');
      continue;
    }
    const array = listFilter.exec(key);
    if (array) {
      const base = array[1].replace(/^attributes\[(\d+)\]$/, 'attribute_$1');
      const next = arrayIndexes.get(base) ?? 0;
      const index = array[2] === '' ? next : Number(array[2]);
      const parameter = `${base}[${index}]`;
      if (filters.has(parameter)) throw invalid(`Listing link repeats the filter ${parameter}.`);
      arrayIndexes.set(base, Math.max(next, index + 1));
      filters.set(parameter, String(positiveInteger(asciiDigits(raw), base)));
      continue;
    }
    if (!singleFilter.test(key)) throw invalid(`Unsupported listing filter: ${key.slice(0, 60)}.`);
    const parameter = key.replace('price[0]', 'price[min]').replace('price[1]', 'price[max]');
    if (filters.has(parameter)) throw invalid(`Listing link repeats the filter ${parameter}.`);
    const value = key === 'q' ? raw.trim() : asciiDigits(raw).trim();
    if (!value) throw invalid(`Empty listing filter: ${key}.`);
    if (parameter.startsWith('price[') && !/^\d{1,12}$/.test(value)) throw invalid('Price filters must be integer Rial amounts.');
    if (parameter === 'sort' && !listingSorts.has(positiveInteger(value, 'Listing sort'))) {
      throw invalid('Unsupported listing sort ID. Copy the URL after picking a sort in Digikala.');
    }
    if (/^(?:has_|only_)/u.test(parameter) && !/^[01]$/.test(value)) {
      throw invalid(`Use 0 or 1 for ${parameter}.`);
    }
    filters.set(parameter, value);
  }
  if (!category && !filters.has('q')) throw invalid('A search link must include q; a category link may omit it.');
  if (category && filters.has('q')) throw invalid('Use /search/?q=... for text search.');
  if (filters.has('price[min]') && filters.has('price[max]') &&
      Number(filters.get('price[min]')) > Number(filters.get('price[max]'))) {
    throw invalid('Minimum price cannot exceed maximum price.');
  }
  filters.sort();
  const canonical = new URL(category ? `/search/category-${category}/` : '/search/', website);
  canonical.search = filters.toString();
  if (startPage !== 1) canonical.searchParams.set('page', String(startPage));
  return { category, filters, source_url: canonical.href, startPage };
}
