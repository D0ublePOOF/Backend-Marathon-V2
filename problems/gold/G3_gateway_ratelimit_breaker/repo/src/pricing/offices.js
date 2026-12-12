function offices(record, service) {
  if (record.service !== service || typeof record.office !== 'string' || !record.office) {
    throw new Error(`invalid office directory for ${service}`);
  }
  if (!Array.isArray(record.stations) || !record.stations.length || record.stations.some(name => !['web', 'print'].includes(name))) {
    throw new Error(`invalid office station for ${service}`);
  }
  return Object.freeze({ office: record.office, stations: new Set(record.stations) });
}
module.exports = { offices };
