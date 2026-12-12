const { createHash } = require('node:crypto');
const { token } = require('../store/snapshot_token');
const { key: identityKey } = require('../store/tenant_identity');

class DeskCache {
  constructor(limit = 256) {
    this.limit = limit;
    this.entries = new Map();
  }

  // Some publishers replace a file without allocating a fresh issue number.
  // A revision pair is a display label, while actual assignment data identifies the decision.
  async resolve(actor, snapshot, member, evaluate) {
    const key = JSON.stringify(identityKey(actor));
    const digest = createHash('sha256').update(JSON.stringify([member, snapshot.catalog])).digest('hex');
    const fingerprint = `${token(snapshot)}:${digest}`;
    const prior = this.entries.get(key);
    if (prior && prior.fingerprint === fingerprint) {
      this.touch(key, prior);
      return prior.work;
    }

    const work = Promise.resolve().then(evaluate).then(actions => Object.freeze([...actions]));
    const entry = { fingerprint, work };
    this.touch(key, entry);
    if (this.entries.size > this.limit) {
      this.entries.delete(this.entries.keys().next().value);
    }
    try {
      return await work;
    } catch (error) {
      if (this.entries.get(key) === entry) this.entries.delete(key);
      throw error;
    }
  }

  touch(key, entry) {
    this.entries.delete(key);
    this.entries.set(key, entry);
  }

  invalidate(actor) {
    this.entries.delete(JSON.stringify(identityKey(actor)));
  }
}
module.exports = { DeskCache };
