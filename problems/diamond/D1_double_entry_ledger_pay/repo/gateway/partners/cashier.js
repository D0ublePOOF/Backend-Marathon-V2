const {text} = require('../validation');
const {major} = require('../money/amount');
module.exports.legacyPayment = r => ({
  op:'post', ref:text(r.bill), from:text(r.payer), to:text(r.payee),
  amount:major(r.yuan), fee:major(r.charge ?? '0')
});
