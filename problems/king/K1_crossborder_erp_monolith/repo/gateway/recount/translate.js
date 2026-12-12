const {translate} = require('./fields');
const {mapping} = require('./aliases');
function normalize(raw,version) { return translate(raw,mapping(version)); }
module.exports = {normalize};
