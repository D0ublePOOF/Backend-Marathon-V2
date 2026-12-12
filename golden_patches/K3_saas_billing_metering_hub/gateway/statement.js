class StatementDesk {
  constructor(ledger) { this.ledger = ledger; this.entries = new Map(); }
  async quote(data) {
    const key = JSON.stringify([data.tenant, data.period]);
    const prior = this.entries.get(key);
    if (prior) {
      const version = await this.ledger.call('generation', data);
      if (version[0] === 200 && version[2] === prior[2]) return prior;
    }
    const reply = await this.ledger.call('quote', data);
    if (reply[0] === 200) this.entries.set(key, reply);
    return reply;
  }
  changed(data) {
    for (const key of this.entries.keys()) {
      if (JSON.parse(key)[0] === data.tenant) this.entries.delete(key);
    }
  }
}
module.exports = { StatementDesk };
