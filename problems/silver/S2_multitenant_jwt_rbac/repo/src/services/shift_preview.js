const { current } = require('../store/snapshot');
const { selectedMember } = require('../store/member');
const { domainCatalog } = require('../store/domain_catalog');
const { available } = require('./health');
const { evaluate } = require('../bridge/rules');

async function shiftPreview(config, actor, shift) {
  const issue = await current(config.directory);
  if (!available(issue)) throw new Error('directory_unavailable');
  const member = selectedMember(issue, actor);
  if (!member) return null;
  const catalog = domainCatalog(issue, actor.tenant);
  const changes = await evaluate(config, { member, catalog, shift });
  return {
    tenant: actor.tenant, user: actor.user, roster: issue.roster, edition: issue.edition,
    from: member.shift, to: shift, gained: changes.gained, lost: changes.lost, kept: changes.kept,
  };
}
module.exports = { shiftPreview };
