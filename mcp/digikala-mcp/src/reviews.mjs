import { createHash } from 'node:crypto';
import { schemaChanged } from './errors.mjs';

const digitSets = ['۰۱۲۳۴۵۶۷۸۹', '٠١٢٣٤٥٦٧٨٩'];
export const asciiDigits = (text) => text.replace(/[۰-۹٠-٩]/gu, (digit) =>
  String(digitSets[0].includes(digit) ? digitSets[0].indexOf(digit) : digitSets[1].indexOf(digit)));

export const textOrNull = (value) => typeof value === 'string' && value.trim() ? value : null;
export const integerOrNull = (value) => Number.isSafeInteger(value) && value >= 0 ? value : null;
const textArray = (value) => Array.isArray(value) ? value.map(textOrNull).filter(Boolean) : [];

export function normalizeReview(raw, productId) {
  const id = integerOrNull(raw?.id);
  if (!id) throw schemaChanged('comment ID');
  const rate = integerOrNull(raw.rate);
  return {
    review_id: id,
    product_id: productId,
    title: textOrNull(raw.title),
    body: textOrNull(raw.body),
    rating: rate >= 1 && rate <= 5 ? rate : null,
    date_label: textOrNull(raw.created_at),
    verified_buyer: typeof raw.is_buyer === 'boolean' ? raw.is_buyer : null,
    likes: integerOrNull(raw.reactions?.likes),
    dislikes: integerOrNull(raw.reactions?.dislikes),
    pros: textArray(raw.advantages),
    cons: textArray(raw.disadvantages),
    seller: textOrNull(raw.purchased_item?.seller?.title),
    color: textOrNull(raw.purchased_item?.color?.title),
  };
}

export function normalizePersian(text) {
  return asciiDigits(text.normalize('NFKC'))
    .replace(/[يى]/gu, 'ی').replace(/ك/gu, 'ک')
    .replace(/[\p{M}\u0640]/gu, '').replace(/[\s\u200c\u200d]+/gu, ' ')
    .trim().toLowerCase();
}

export function matchesReview(review, options) {
  if (options.verified_only && review.verified_buyer !== true) return false;
  if (options.min_rating != null && (review.rating == null || review.rating < options.min_rating)) return false;
  if (options.max_rating != null && (review.rating == null || review.rating > options.max_rating)) return false;
  if (!options.keyword) return true;
  return normalizePersian([review.title, review.body, ...review.pros, ...review.cons].filter(Boolean).join(' '))
    .includes(normalizePersian(options.keyword));
}

export function summarizeReviews(reviews) {
  const histogram = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0 };
  let rated = 0;
  let stars = 0;
  let buyers = 0;
  let withText = 0;
  for (const review of reviews) {
    if (review.rating !== null) {
      histogram[review.rating]++;
      rated++;
      stars += review.rating;
    }
    if (review.verified_buyer === true) buyers++;
    if (review.body || review.title) withText++;
  }
  return {
    review_count: reviews.length,
    rated_count: rated,
    average_rating: rated ? Math.round(stars / rated * 100) / 100 : null,
    rating_histogram: histogram,
    verified_buyer_count: buyers,
    text_review_count: withText,
  };
}

export function queryKey(kind, source, settings) {
  return createHash('sha256').update(JSON.stringify([kind, source, settings])).digest('base64url').slice(0, 22);
}
