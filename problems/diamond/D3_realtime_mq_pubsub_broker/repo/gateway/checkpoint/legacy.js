function translate(raw) {
  if (raw.op === 'legacyCheckpoint') return {...raw,op:'captureCheckpoint',lane:raw.channel,group:raw.station,mark:raw.ticket,now:raw.time};
  if (raw.op === 'legacyCheckpointPage') return {...raw,op:'pageCheckpoint',lane:raw.channel,group:raw.station,mark:raw.ticket};
  return raw;
}
module.exports = { translate };
