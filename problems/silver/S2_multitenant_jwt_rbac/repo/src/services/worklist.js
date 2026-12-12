const { current } = require('../store/snapshot');
const { selectedMember } = require('../store/member');

async function atWork(config, actor, shift) {
  const issue = await current(config.directory);
  if (!selectedMember(issue, actor)) return null;
  const records = issue.tenants[actor.tenant].work_log || [];
  const ready = records.filter(row => row.kind === 'open' && row.owner === actor.user)
    .map(({ ticket, action }) => ({ ticket, action }));
  return { shift, ready, parked: [] };
}
module.exports = { atWork };
