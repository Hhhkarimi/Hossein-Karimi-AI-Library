export class DigikalaError extends Error {
  constructor(code, message, { upstreamStatus, retryable = false } = {}) {
    super(message);
    this.name = 'DigikalaError';
    this.code = code;
    this.upstreamStatus = upstreamStatus;
    this.retryable = retryable;
  }

  toJSON() {
    return {
      code: this.code,
      message: this.message,
      retryable: this.retryable,
      ...(this.upstreamStatus == null ? {} : { upstream_status: this.upstreamStatus }),
    };
  }
}

export function invalid(message) {
  return new DigikalaError('INVALID_INPUT', message);
}

export function schemaChanged(description) {
  return new DigikalaError('UPSTREAM_SCHEMA_CHANGED', `Unexpected Digikala response for ${description}.`);
}
