const {identifier} = require('./identifiers');

function readRoster(labels, version) {
  if (!Array.isArray(labels)) throw Error('invalid sample roster');
  return labels.map(label => {
    const value = identifier(label, version);
    if (!value.isWellFormed()) throw Error('invalid sample label');
    return value;
  });
}
module.exports = {readRoster};
