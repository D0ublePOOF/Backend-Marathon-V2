const {cargo, schedule, readField, record} = require('./cargoImport');

const headers = {
  v1: {claim:'case_no', notice:'change_no', base:'prior', book:'batch_book', statement:'bank_sheet',
       through:'work_to', lines:'cargo', covers:'coverage', edition:'folio', version:'form_no',
       cut:'source_as_of', delivery:'courier'},
  v2: {claim:'claim_id', notice:'form_ref', base:'base_version', book:'book_id', statement:'statement_id',
       through:'through_no', lines:'cargo_rows', covers:'voucher_rows', edition:'edition_id', version:'form_version',
       cut:'source_cut', delivery:'delivery_id'},
};
const counters = {
  v1: {origin:'received', cost:'valued', bank:'matched'},
  v2: {origin:'origin_seq', cost:'cost_seq', bank:'bank_gen'},
};

function cut(version, input) {
  if (!record(input)) return input;
  const result = {...input};
  for (const [name, alias] of Object.entries(counters[version])) readField(result, name, alias);
  return result;
}

function translateClaim(version, action, input) {
  if (!action.startsWith('recall-') &&
      !(action === 'report' && ['recall_postings','recall_reserve'].includes(input.report))) return input;
  if (version !== 'v1') return input;
  const result = {...input};
  readField(result, 'tenant', version === 'v1' ? 'merchant' : 'account');
  const decoders = {lines: value => cargo(version, value), covers: value => schedule(version, value),
                    cut: value => cut(version, value)};
  for (const [name, alias] of Object.entries(headers[version])) readField(result, name, alias, decoders[name]);
  return result;
}

module.exports = {translateClaim};
