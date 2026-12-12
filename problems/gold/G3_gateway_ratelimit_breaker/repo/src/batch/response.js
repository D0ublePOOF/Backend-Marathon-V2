function response(legacy, lines) {
  if (legacy) return { entries: lines.map(({ service, statuses }) => ({ route: service, codes: statuses })) };
  return { items: lines.map(({ service, statuses }) => ({ service, statuses })) };
}
module.exports = { response };
