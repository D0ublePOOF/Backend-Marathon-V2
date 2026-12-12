const fs = require('node:fs');
function profiles() {
  return new Map(fs.readdirSync('formats').filter(n => n.endsWith('.json')).map(n =>
    [n.slice(0, -5), JSON.parse(fs.readFileSync('formats/' + n, 'utf8'))]));
}
function decode(profile, data) {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return null;
  const keys = profile.fields;
  const req = { id: data[keys.id], expected: data[keys.rev], mode: data[keys.mode], text: data[keys.text],
    from: data[keys.from], until: data[keys.until], unit: profile.unit };
  if (typeof req.id !== 'string' || !req.id || !req.id.isWellFormed() || !Number.isSafeInteger(req.expected) || !['cut','replace','retire'].includes(req.mode)
      || (req.mode !== 'retire' && (typeof req.text !== 'string' || !req.text.isWellFormed()))) return null;
  return req;
}
module.exports = { profiles, decode };
