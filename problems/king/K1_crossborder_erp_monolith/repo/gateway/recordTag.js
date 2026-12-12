const {entityTag} = require('./vendor/entityTag');

function responseTag(action, result) {
  if (action !== 'clearance-evidence' || result.status !== 200) return undefined;
  return entityTag(JSON.stringify(result.body));
}
module.exports = {responseTag};
