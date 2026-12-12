function text(value) {
  if (value === undefined) return '';
  if (typeof value !== 'string' || value.includes('\u0000') || Array.from(value).length > 240) throw new Error('invalid handoff note');
  return value;
}
module.exports = {text};
