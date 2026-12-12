class CustomerView {
  constructor(store) {
    this.store = store;
  }
  async dispatch(r) {
    return this.store.request(r);
  }
}
module.exports = {CustomerView};
