function redirectResult(target) {
  return { status: 302, location: String(target) };
}
module.exports = { redirectResult };

