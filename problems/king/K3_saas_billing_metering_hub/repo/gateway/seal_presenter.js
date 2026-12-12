const { etag } = require('./vendor/etag');
const { present } = require('./money_wire');

function statement(res, request, status, result) {
  const body = present(result, true);
  if (status < 300) res.setHeader('ETag', etag(body.seal));
  res.status(status).json(body);
}
module.exports = { statement };
