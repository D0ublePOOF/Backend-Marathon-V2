function isRetired(link, now) {
  return link.expires !== null && now >= link.expires;
}
module.exports = { isRetired };
