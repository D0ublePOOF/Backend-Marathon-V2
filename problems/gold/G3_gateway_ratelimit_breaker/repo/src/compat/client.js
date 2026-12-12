function clientOf(req, legacy) {
  const name = legacy ? req.get('x-customer') : req.get('x-api-key');
  const identity = legacy ? name?.toLowerCase() : name;
  return Buffer.from(identity || 'anonymous', 'utf8').toString('hex');
}
module.exports = { clientOf };
