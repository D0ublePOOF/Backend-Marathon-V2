const fs = require('node:fs');
function formats() {
  return new Map(fs.readdirSync('imports').filter(n => n.endsWith('.json') && !['review-aliases.json', 'night-aliases.json', 'seal-aliases.json', 'calendar-aliases.json', 'handoff-aliases.json'].includes(n)).map(n => [
    n.slice(0,-5), JSON.parse(fs.readFileSync('imports/' + n, 'utf8'))]));
}
function read(layout, body) {
  const record = {};
  for (const [field, name] of Object.entries(layout.fields)) if (Object.hasOwn(body,name)) record[field]=body[name];
  if (layout.serial === 'decimal' && typeof record.id === 'string') record.id = String(Number(record.id));
  return record;
}
module.exports = { formats, read };
