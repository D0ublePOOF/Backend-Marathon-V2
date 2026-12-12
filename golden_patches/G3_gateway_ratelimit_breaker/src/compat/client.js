function clientOf(req, legacy) {
  const name = legacy ? req.get('x-customer') : req.get('x-api-key');
  const identity = String(name || 'anonymous').normalize('NFC');
  return Buffer.from(identity, 'utf8').toString('hex');
}
module.exports = { clientOf };
