class DeskCache {
  constructor() { this.entries = new Map(); }
  visible(actor, generation, live) {
    const key = JSON.stringify([actor.tenant, actor.user]);
    const prior = this.entries.get(key);
    const codes = prior && prior.roster === generation.roster ? prior.codes : live;
    this.entries.set(key, { roster: generation.roster, codes });
    const shown = new Set(codes);
    return live.filter(code => shown.has(code));
  }
}
module.exports = { DeskCache };
