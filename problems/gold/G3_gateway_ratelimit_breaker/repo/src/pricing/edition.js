const { day } = require('./clock');
const { group } = require('./sections');
const { digest } = require('./SHA256');
function edition(rows, at, legacy) {
  const book = { businessDay: day(at), desk: legacy ? 'print' : 'web', offices: group(rows) };
  return { ...book, digest: digest(JSON.stringify(book)) };
}
module.exports = { edition };
