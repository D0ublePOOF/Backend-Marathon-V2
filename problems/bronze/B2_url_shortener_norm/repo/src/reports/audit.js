function snapshot(link, totals) {
  return { code: link.code, clicks: totals.clicks, daily: totals.daily };
}
module.exports = { snapshot };

