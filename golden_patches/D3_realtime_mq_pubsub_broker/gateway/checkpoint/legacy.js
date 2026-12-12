function translate(raw) {
  if (raw.op === 'legacyCheckpoint') return { op:'captureCheckpoint',lane:raw.channel,group:raw.station,
    mark:raw.ticket,now:raw.time };
  if (raw.op === 'legacyCheckpointPage') return { op:'pageCheckpoint',lane:raw.channel,group:raw.station,
    mark:raw.ticket,after:raw.since,limit:raw.rows,state:raw.status };
  return raw;
}
module.exports = { translate };
