const {aliases} = require('./handoff/aliases');
const {normalizeFields} = require('./closeout/fields');
const {code} = require('./recount/references');
const {revision} = require('./recount/revision');
const {digest} = require('./recount/digest');
const {text} = require('./handoff/deskNote');

const tenants = new Map([['v1','merchant'], ['v2','account']]);

function handoff(version, action, raw) {
  if (!action.startsWith('handoff-')) return raw;
  const body = normalizeFields(raw,aliases(version));
  const tenant = body.tenant ?? body[tenants.get(version)];
  const result = {tenant, handoff:code(body.handoff), wire_version:version};
  if (action === 'handoff-freeze') {
    result.packet = code(body.packet);
    result.recount = code(body.recount);
    result.revision = revision(body.revision);
  } else if (action === 'handoff-ack') {
    result.digest = digest(body.digest);
    result.revision = revision(body.revision);
    result.note = text(body.note);
  }
  return result;
}
module.exports = {handoff};
