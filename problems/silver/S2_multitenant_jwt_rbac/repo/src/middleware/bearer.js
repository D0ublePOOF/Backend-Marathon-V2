function bearer(header) {
  const [scheme, token] = String(header || '').split(' ');
  return scheme === 'Bearer' && token ? token : '';
}
module.exports = { bearer };

