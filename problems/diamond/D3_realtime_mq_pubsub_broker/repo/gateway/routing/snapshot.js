class Snapshots {
  constructor(journal) {
    this.journal = journal;
    this.lanes = new Map();
  }
  drop(lane) { this.lanes.delete(lane); }
  async forLane(lane) {
    if (!this.lanes.has(lane)) {
      const view = await this.journal.request({op: 'catalog', lane});
      this.lanes.set(lane, view);
    }
    return this.lanes.get(lane);
  }
}
module.exports = {Snapshots};
