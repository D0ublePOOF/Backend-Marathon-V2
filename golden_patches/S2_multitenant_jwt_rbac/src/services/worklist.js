const { current } = require('../store/snapshot');
const { selectedMember } = require('../store/member');
const { domainCatalog } = require('../store/domain_catalog');
const { available } = require('./health');
const { evaluate } = require('../bridge/rules');
const { assignmentsAt } = require('./work_journal');

async function atWork(config, actor, shift) {
  const issue = await current(config.directory);
  if (!available(issue)) throw new Error('directory_unavailable');
  const member = selectedMember(issue, actor);
  if (!member) return null;
  const branch = issue.tenants[actor.tenant];
  const catalog = domainCatalog(issue, actor.tenant);
  const menu = await evaluate(config, { member: { ...member, shift }, catalog });
  const actions = new Set(menu.actions);
  const sheet = { shift, ready: [], parked: [] };
  for (const { ticket, action } of assignmentsAt(branch, shift, actor.user)) {
    const bucket = actions.has(action) ? sheet.ready : sheet.parked;
    bucket.push({ ticket, action });
  }
  return sheet;
}
module.exports = { atWork };
