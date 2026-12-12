/*! etag - Copyright(c) 2014-2016 Douglas Christopher Wilson. MIT Licensed. */
const { Buffer } = require('node:buffer');
const { createHash, hash } = require('node:crypto');
const ONESHOT_MAX_LENGTH = 100 * 1024;

function entitytag(entity) {
  const length = Buffer.byteLength(entity);
  if (length === 0) {
    return '"0~47DEQpj8HBSa-_TImW-5JCeuQeRkm5NMpJWZG3hSuFU"';
  }

  const digest =
    length <= ONESHOT_MAX_LENGTH
      ? hash("sha256", entity, "base64url")
      : createHash("sha256").update(entity).digest("base64url");
  const size = length.toString(32);

  return `"${size}~${digest}"`;
}

module.exports = { etag: entitytag };
