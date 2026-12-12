const mappings = new Map([
  ['v1',{packet:'envelope',recount:'paper',revision:'cutoff',lines:'shelves',digest:'counter_seal'}],
  ['v2',{packet:'packet_id',recount:'count_no',revision:'book_revision',lines:'scans',digest:'checksum'}],
  ['v3',{}],
]);
const rows = new Map([
  ['v1',{warehouse:'depot',units:'quantity'}], ['v2',{warehouse:'bin',units:'scanned'}], ['v3',{}],
]);
const mapping = version => mappings.get(version);
const lineMapping = version => rows.get(version);
module.exports = {mapping,lineMapping};
