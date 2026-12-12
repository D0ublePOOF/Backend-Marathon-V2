const {recoveryAlias} = require('./recovery/aliases');
const {translateFields} = require('./recovery/fields');
const {assertRevision} = require('./recovery/revision');
const {document} = require('./recovery/reference');
const {reasonText} = require('./recovery/reason');

function recovery(version, action, raw) {
  if (!action.startsWith('closeout-recovery-')) return raw;
  const body = translateFields(raw, recoveryAlias(version));
  const result = {
    ...body,
    closeout:document(body.closeout), recovery:document(body.recovery), wire_version:version,
  };
  if (action === 'closeout-recovery-commit') {
    result.revision = assertRevision(body.revision);
    result.reason = reasonText(body.reason);
  }
  return result;
}
module.exports = {recovery};
