const {text} = require('../validation');
const {canonical} = require('./bankRevision');
const {evidence} = require('./evidence');
const {normalizeRows} = require('./reviewRows');

function request(raw) {
  const legacy = raw.op === 'legacyReviewBank';
  const batch = text(raw[legacy ? 'sheet' : 'batch']);
  const upload = text(raw[legacy ? 'tape' : 'upload']);
  if (raw.op === 'bankReviewRead') return {op:raw.op, batch, upload};
  return {
    op:'bankReview', batch, upload,
    review:text(raw[legacy ? 'ticket' : 'review']),
    revision:canonical(raw[legacy ? 'serial' : 'revision']),
    comment:evidence(raw[legacy ? 'notes' : 'comment']),
    dispositions:normalizeRows(raw[legacy ? 'items' : 'dispositions'], legacy),
  };
}
module.exports = {request};
