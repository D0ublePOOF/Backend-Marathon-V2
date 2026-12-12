function units(record, legacy, now, hasContract) {
  const station = legacy ? 'print' : 'web';
  return hasContract && record.active(now) && record.stations.has(station) ? record.negotiated : record.standard;
}
module.exports = { units };
