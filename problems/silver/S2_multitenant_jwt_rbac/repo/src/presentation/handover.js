function mobileHandover(comparison) {
  const choices = codes => codes.map(code => ({ code }));
  return {
    badge: comparison.user, organisation: comparison.tenant,
    roster: comparison.roster, revision: comparison.edition, from: comparison.from, to: comparison.to,
    add: choices(comparison.gained), remove: choices(comparison.lost), keep: choices(comparison.kept),
  };
}
module.exports = { mobileHandover };
