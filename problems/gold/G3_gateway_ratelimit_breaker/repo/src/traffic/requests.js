function routes(tariffs) {
  const prices = new Set(tariffs.flatMap(tariff => [tariff.route,tariff.legacy]));
  return req => prices.has(req.path) ? 'web' : null;
}
module.exports = { routes };
