const MISSING_LINK = Object.freeze({ error: 'missing' });
function missingLink() {
  return [404, MISSING_LINK];
}
module.exports = { missingLink };
