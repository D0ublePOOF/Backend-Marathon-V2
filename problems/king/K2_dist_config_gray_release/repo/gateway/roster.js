const {identifier} = require('./identifiers');

const readRoster = (labels, version) => {
  if (!Array.isArray(labels)) throw Error('invalid sample roster');
  return labels.map(label => identifier(label, version).trim().normalize());
};
module.exports = {readRoster};
