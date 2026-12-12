const {Snapshots} = require('./snapshot');
const {matches} = require('./matcher');

class RouteTable {
  constructor(journal) {
    this.journal = journal;
    this.snapshots = new Snapshots(journal);
  }
  async publish(r) {
    const snapshot = await this.snapshots.forLane(r.lane);
    const targets = snapshot.rules.filter(rule => matches(rule.pattern, r.topic)).map(rule => rule.group);
    return this.journal.request({...r, epoch:snapshot.epoch, targets:[...new Set(targets)].sort()});
  }
  async dispatch(r) {
    if (r.op === 'publish') {
      let result;
      do {
        result = await this.publish(r);
        if (result.code === 'CATALOG_MOVED') this.snapshots.drop(r.lane);
      } while (result.code === 'CATALOG_MOVED');
      return result;
    }
    const result = await this.journal.request(r);
    if (r.op === 'subscribe' && result.ok) this.snapshots.drop(r.lane);
    return result;
  }
}
module.exports = {RouteTable};
