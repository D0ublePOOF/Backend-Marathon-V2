const yaml = require('../vendor/js-yaml');

function parse(document) {
  return yaml.load(document);
}
function render(value) {
  return yaml.dump(value);
}
module.exports = {parse,render};
