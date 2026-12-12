function token(snapshot) {
  return `${snapshot.roster || 0}:${snapshot.edition || 0}`;
}
module.exports = { token };

