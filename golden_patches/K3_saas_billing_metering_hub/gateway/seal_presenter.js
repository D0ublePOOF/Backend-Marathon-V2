const { etag } = require('./vendor/etag');
const { present } = require('./money_wire');

function statement(res, request, status, result, allowConditional) {
  const body = present(result, true);
  if (status >= 300) return res.status(status).json(body);
  const encoded = JSON.stringify(body);
  const tag = etag(encoded);
  res.setHeader('ETag', tag);
  const supplied = request.get('If-None-Match');
  const stale = supplied && supplied.split(',').some(value => {
    const candidate = value.trim();
    return candidate === '*' || candidate.replace(/^W\//, '') === tag;
  });
  if (allowConditional && stale) return res.status(304).end();
  return res.status(status).type('application/json').send(encoded);
}
module.exports = { statement };
