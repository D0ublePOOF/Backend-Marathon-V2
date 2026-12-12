const {normalize} = require('./recount/translate');
const {decodeRows} = require('./recount/rows');
const {code} = require('./recount/references');
const {revision} = require('./recount/revision');
const {digest} = require('./recount/digest');

function recount(version, action, raw) {
  if (!action.startsWith('recount-')) return raw;
  const result = normalize(raw,version);
  result.packet = code(result.packet);
  result.recount = code(result.recount);
  result.wire_version = version;
  if (action === 'recount-stage') {
    result.revision = revision(result.revision);
    result.lines = decodeRows(result.lines, version);
  } else if (action === 'recount-approve') {
    result.revision = revision(result.revision);
    result.digest = digest(result.digest);
  }
  return result;
}
module.exports = {recount};
