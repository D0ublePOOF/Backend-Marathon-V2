function utcDay(at) {
  return new Date(at).toISOString().slice(0, 10);
}
module.exports = { utcDay };
