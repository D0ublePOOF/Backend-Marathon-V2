function reject(status, message) {
  throw Object.assign(new Error(message), {code:'SPOOL_FORM', status});
}
function name(value) {
  if (typeof value !== 'string' || !value.trim()) reject(400,'INVALID_FORM');
  return value;
}
function number(value, min) {
  if (!Number.isSafeInteger(value) || value < min) reject(400,'INVALID_FORM');
  return value;
}
function gates(source) {
  if (source === undefined) return [];
  if (!Array.isArray(source)) reject(400,'INVALID_FORM');
  const groups = new Map();
  for (const raw of source) {
    if (!Array.isArray(raw) || raw.length === 0) reject(400,'INVALID_FORM');
    const group = [...new Set(raw.map(name))].sort();
    groups.set(JSON.stringify(group),group);
  }
  return [...groups.keys()].sort().map(key => groups.get(key));
}
function jobForm(body, desk, legacy) {
  const ref = name(legacy ? body?.ticket : body?.job);
  const start = number(legacy ? body.from : body.open, 0);
  const end = number(legacy ? body.to : body.close, 0);
  if (end <= start) reject(400,'INVALID_FORM');
  const rows = desk.rowsFor(body, legacy);
  if (!rows) reject(400,'INVALID_FORM');
  const requires = gates(legacy ? body.bundles : body.requires);
  const key = JSON.stringify([start,end,rows.map(row => [row.service,row.quantity]),requires]);
  return {ref,start,end,rows,requires,key};
}
function runForm(body) {
  return {sheet:name(body?.sheet), budget:number(body.budget,1)};
}
module.exports = { name, reject, jobForm, runForm };
