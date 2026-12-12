const limit = 8;

function string(value, max = 160) {
  return typeof value === 'string' && value.length > 0 && value.length <= max && value.isWellFormed();
}

function whole(value, min, max) {
  return Number.isSafeInteger(value) && min <= value && value <= max;
}

function object(value) {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

module.exports = { limit, string, whole, object };
