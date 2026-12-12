function printRow(requested, inspection) {
  if (!inspection) return { code: requested, state: 'missing', target: null };
  const { link, retired } = inspection;
  return { code: link.code, state: retired ? 'expired' : 'ready', target: retired ? null : link.target };
}
module.exports = { printRow };
