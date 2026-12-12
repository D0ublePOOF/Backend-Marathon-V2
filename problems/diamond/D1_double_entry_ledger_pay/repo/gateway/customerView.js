class CustomerView {
  constructor(store) {
    this.store = store;
    this.balances = new Map();
  }
  async dispatch(r) {
    if (r.op !== 'balance') {
      const result = await this.store.request(r);
      if (result.ok && ['post', 'open', 'reverse'].includes(r.op)) this.balances.clear();
      return result;
    }
    const cached = this.balances.get(r.account);
    if (cached) return cached;
    const result = await this.store.request(r);
    if (result.ok) this.balances.set(r.account, result);
    return result;
  }
}
module.exports = {CustomerView};
