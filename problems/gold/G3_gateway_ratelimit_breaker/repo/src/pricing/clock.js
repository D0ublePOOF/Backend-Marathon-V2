function day(now) {
  const iso = new Date(now).toISOString();
  return iso.slice(0, iso.indexOf('T'));
}
module.exports = { day };
