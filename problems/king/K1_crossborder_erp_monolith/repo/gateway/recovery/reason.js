function reasonText(v) {
  if (typeof v !== 'string' || !v.trim() || Array.from(v).length > 250) throw new Error('invalid recovery reason');
  return v;
}
module.exports = {reasonText};
