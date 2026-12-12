const {normalizeFields} = require('../closeout/fields');
function translateFields(fields, aliases) { return normalizeFields(fields, aliases); }
module.exports = {translateFields};
