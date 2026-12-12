const {text, InputError} = require('./validation');
const {minor} = require('./money/amount');
const {legacyPayment} = require('./partners/cashier');
const {packet: closeDesk} = require('./partners/closeDesk');
const {packet: bankDesk} = require('./partners/bankDesk');
const {page: closePage} = require('./wire/closingPage');
const {certificate} = require('./wire/closeCertificate');
const {request: reviewDesk} = require('./wire/closeRemediation');

function normalize(r) {
  const remittance = require('./wire/remittance');
  if (remittance.operations.has(r.op)) return remittance.packet(r);
  switch (r.op) {
    case 'closingTurnover':
    case 'legacyAccountTurnover': return require('./wire/turnover').turnover(r);
    case 'legacyPay': return legacyPayment(r);
    case 'bankStage':
    case 'legacyBankStage':
    case 'bankRead':
    case 'bankPublish': return bankDesk(r);
    case 'closingLedger':
    case 'legacyClosingLedger':
    case 'closingVoucher': return closePage(r);
    case 'closingCertificate':
    case 'verifyCertificate': return certificate(r);
    case 'bankReview':
    case 'legacyReviewBank':
    case 'bankReviewRead': return reviewDesk(r);
    case 'legacyClose':
    case 'closingPreview':
    case 'closingCommit':
    case 'closingRead': return closeDesk(r);
    case 'post':
      return {op:r.op, ref:text(r.ref), from:text(r.from), to:text(r.to),
              amount:minor(r.amount), fee:minor(r.fee ?? '0')};
    case 'open': return {op:r.op, account:text(r.account), opening:minor(r.opening)};
    case 'balance': return {op:r.op, account:text(r.account)};
    case 'reverse': return {op:r.op, ref:text(r.ref), undo:text(r.undo)};
    case 'statement': return {op:r.op, ref:text(r.ref)};
    case 'report': return {op:r.op, name:text(r.name)};
    case 'health': return {op:r.op};
    default: throw new InputError();
  }
}
module.exports = {normalize};
