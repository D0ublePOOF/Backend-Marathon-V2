function bytePoint(body, pos, unit) {
  if (!Number.isSafeInteger(pos) || pos < 0) return -1;
  if (unit === 'byte') return pos;
  if (unit === 'scalar') {
    const points = Array.from(body);
    return pos <= points.length ? Buffer.byteLength(points.slice(0, pos).join('')) : -1;
  }
  if (pos > body.length || (pos < body.length && /[\uDC00-\uDFFF]/.test(body[pos]))) return -1;
  return Buffer.byteLength(body.slice(0, pos));
}
function splice(body, from, until, replacement, unit) {
  const bytes = Buffer.from(body);
  const a = bytePoint(body, from, unit), b = bytePoint(body, until, unit);
  if (a < 0 || b < a || b > bytes.length || (bytes[a] & 192) === 128 || (bytes[b] & 192) === 128) return null;
  return Buffer.concat([bytes.subarray(0, a), Buffer.from(replacement), bytes.subarray(b)]).toString('utf8');
}
module.exports = { splice };
