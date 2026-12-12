class Refusal extends Error {
  constructor(status, code) {
    super(code);
    this.status = status;
  }
}

function stop(status, code) {
  throw new Refusal(status, code);
}

function string(input) {
  if (typeof input !== 'string' || !input.isWellFormed()) stop(422,'packet');
  return input;
}

function name(input) {
  const value = string(input);
  if (value.length === 0 || Array.from(value).length > 96) stop(422,'packet');
  return value;
}

function whole(value, min = 0) {
  if (!Number.isSafeInteger(value) || value < min) stop(422,'packet');
  return value;
}

function object(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) stop(422,'packet');
  return value;
}

function array(value) {
  if (!Array.isArray(value)) stop(422,'packet');
  return value;
}

function cmp(a, b) {
  const x = Array.from(a), y = Array.from(b);
  for (let i = 0; i < Math.min(x.length,y.length); i++) {
    const diff = x[i].codePointAt(0) - y[i].codePointAt(0);
    if (diff) return diff;
  }
  return x.length - y.length;
}

function unit(value = 'scalar') {
  if (!['scalar','byte','utf16'].includes(value)) stop(422,'packet');
  return value;
}

function width(char, kind) {
  if (kind === 'byte') return Buffer.byteLength(char);
  if (kind === 'utf16') return char.length;
  return 1;
}

function offsets(chars, kind) {
  const bounds = [0];
  for (const char of chars) bounds.push(bounds.at(-1) + width(char,kind));
  return bounds;
}

function interval(chars, start, end, kind, defaults = false) {
  const bounds = offsets(chars,unit(kind));
  const lower = defaults && start === undefined ? 0 : whole(start);
  const upper = defaults && end === undefined ? bounds.at(-1) : whole(end);
  const lo = bounds.indexOf(lower), hi = bounds.indexOf(upper);
  if (lo < 0 || hi < lo) stop(422,'range');
  return [lo,hi];
}

function toScalar(chars, offset, kind) {
  const at = offsets(chars,kind).indexOf(offset);
  return at < 0 ? null : at;
}

function fromScalar(chars, offset, kind) {
  return offsets(chars,kind)[offset];
}

module.exports = {
  Refusal,stop,string,name,whole,object,array,cmp,
  unit,offsets,interval,toScalar,fromScalar,
};
