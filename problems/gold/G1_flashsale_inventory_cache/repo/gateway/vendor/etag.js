/*!
 * etag
 * Copyright(c) 2014-2016 Douglas Christopher Wilson
 * MIT Licensed. Source and license recorded in UPSTREAM_ATTRIBUTION.md.
 */
const { Buffer } = require('node:buffer');
const { createHash, hash } = require('node:crypto');
const ONESHOT_MAX_LENGTH = 100 * 1024;

function entityTag(entity) {
  const length = Buffer.byteLength(entity);
  if (length === 0) return '"0~47DEQpj8HBSa-_TImW-5JCeuQeRkm5NMpJWZG3hSuFU"';
  const digest = length <= ONESHOT_MAX_LENGTH
    ? hash('sha256', entity, 'base64url')
    : createHash('sha256').update(entity).digest('base64url');
  return `"${length.toString(32)}~${digest}"`;
}

module.exports = { entityTag };
