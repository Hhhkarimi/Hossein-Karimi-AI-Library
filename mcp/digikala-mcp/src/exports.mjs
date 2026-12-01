import { randomUUID } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { DigikalaError } from './errors.mjs';

const columns = [
  'product_id', 'product_url', 'product_title', 'review_id', 'title', 'body', 'rating', 'date_label',
  'verified_buyer', 'likes', 'dislikes', 'pros', 'cons', 'seller', 'color',
];

function csvCell(value) {
  if (value == null) return '';
  if (typeof value !== 'string') return String(value);
  const isFormula = /^[\p{White_Space}\p{Cf}]*[=+\-@＝＋－＠]|^[\t\r\n]/u.test(value);
  return '"' + (isFormula ? "'" : '') + value.replaceAll('"', '""') + '"';
}

export function reviewCsv(result) {
  const products = result.kind === 'product_reviews' ? [result] : result.products;
  const rows = products.flatMap((product) => (product.reviews ?? []).map((review) => {
    const row = {
      ...review,
      product_url: product.product_url,
      product_title: product.title,
      pros: JSON.stringify(review.pros),
      cons: JSON.stringify(review.cons),
    };
    return columns.map((column) => csvCell(row[column])).join(',');
  }));
  return '\uFEFF' + [columns.join(','), ...rows, ''].join('\r\n');
}

export class ReviewExporter {
  constructor(directory = process.env.DIGIKALA_EXPORT_DIR || 'exports') {
    this.directory = resolve(directory);
  }

  async write(result, format) {
    const filename = `digikala-reviews-${randomUUID()}.${format}`;
    const file = join(this.directory, filename);
    const content = format === 'csv' ? reviewCsv(result) : JSON.stringify(result, null, 2) + '\n';
    try {
      await mkdir(this.directory, { recursive: true, mode: 0o700 });
      await writeFile(file, content, { encoding: 'utf8', flag: 'wx', mode: 0o600 });
    } catch (error) {
      throw new DigikalaError('EXPORT_FAILED', `Cannot write to the configured export directory (${error.code ?? 'I/O error'}).`);
    }

    return {
      kind: 'review_export',
      format,
      file,
      row_count: result.sample.review_count,
      fetched_at: result.fetched_at,
      review_filters: result.review_filters,
      sample: result.sample,
      coverage: result.kind === 'product_reviews' ? {
        product_url: result.product_url,
        scanned_reviews: result.scanned_reviews,
        source_total_reviews: result.source_total_reviews,
        next_cursor: result.next_cursor,
      } : {
        source_url: result.source_url,
        forwarded_filter_params: result.forwarded_filter_params,
        next_listing_cursor: result.next_listing_cursor,
        products: result.products.map(({ product_id, product_url, status, next_cursor, error, source_total_reviews }) =>
          ({ product_id, product_url, status, next_cursor, error, source_total_reviews })),
      },
    };
  }
}
