const names = new Map([
  ['v1',{handoff:'folio',packet:'envelope',recount:'paper',revision:'cutoff',digest:'seal',note:'memo'}],
  ['v2',{handoff:'file_id',packet:'packet_id',recount:'count_no',revision:'book_revision',digest:'checksum',note:'stamp'}],
  ['v3',{}],
]);
const aliases = version => names.get(version);
module.exports = {aliases};
