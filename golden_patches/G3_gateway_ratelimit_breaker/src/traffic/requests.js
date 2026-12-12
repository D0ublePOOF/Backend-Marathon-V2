function routes(tariffs) {
  const mapping = new Map([['POST /gateway/batches','web'],['POST /legacy/print-batch','print']]);
  for (const tariff of tariffs) {
    mapping.set('GET ' + tariff.route, 'web');
    mapping.set('GET ' + tariff.legacy, 'print');
  }
  return req => mapping.get(req.method + ' ' + req.path);
}
module.exports = { routes };
