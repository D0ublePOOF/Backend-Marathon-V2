function index(tariffs) {
  return new Map(tariffs.flatMap(tariff => [tariff.service, tariff.legacy].map(key => [key, tariff])));
}
function plan(items, fees, legacy) {
  if (!Array.isArray(items) || items.length < 1 || items.length > 24) return null;
  const rows = [];
  for (const item of items) {
    const tariff = fees.get(item?.service);
    if (!tariff || !Number.isSafeInteger(item.quantity) || item.quantity < 1 || item.quantity > 24) return null;
    rows.push({ service: tariff.service, path: legacy ? tariff.legacy : tariff.route,
      weight: tariff.weight, quantity: item.quantity });
  }
  return rows.reduce((count, row) => count + row.quantity, 0) <= 24 ? rows : null;
}
module.exports = { index, plan };
