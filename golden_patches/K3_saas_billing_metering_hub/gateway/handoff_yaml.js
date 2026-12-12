const yaml = require('../vendor/js-yaml');

function parse(document) {
  if (typeof document !== 'string' || Buffer.byteLength(document,'utf8') > 64 * 1024) {
    throw new TypeError('handoff document');
  }
  try {
    return yaml.load(document, {schema:yaml.FAILSAFE_SCHEMA});
  } catch (error) {
    if (error instanceof yaml.YAMLException) throw new TypeError('handoff syntax');
    throw error;
  }
}
function render(value) {
  return yaml.dump(value, {lineWidth:-1, noRefs:true, sortKeys:true});
}
module.exports = {parse,render};
