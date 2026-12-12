const lunr = require('../../../vendor/lunr/load');

const {apply} = require('./pipeline');

function compile(rows, policy) {
  return lunr(function configure() {
    apply(this, lunr, policy);
    this.ref('id');
    this.field('body');
    for (const row of rows) this.add(row);
  });
}
module.exports = {compile};
