const { entityTag } = require('../vendor/etag');

function write(res, body) {
  const payload = Buffer.from(JSON.stringify(body), 'utf8');
  return res.set({ 'Cache-Control': 'private, no-cache', ETag: entityTag(payload) })
    .type('application/json').send(payload);
}

module.exports = { write };
