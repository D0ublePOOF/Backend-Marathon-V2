function record(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

function stringList(value) {
  return Array.isArray(value) && value.every(code => typeof code === 'string');
}

function roleTable(value) {
  return record(value) && Object.values(value).every(role =>
    record(role) && ['actions', 'includes'].every(field =>
      !Object.hasOwn(role, field) || stringList(role[field])));
}
module.exports = { record, stringList, roleTable };
