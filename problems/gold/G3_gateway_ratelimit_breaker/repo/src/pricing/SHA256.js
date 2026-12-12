const { createHash } = require('node:crypto');
function digest(text) { return createHash('sha256').update(text, 'utf8').digest('hex'); }
module.exports = { digest };
