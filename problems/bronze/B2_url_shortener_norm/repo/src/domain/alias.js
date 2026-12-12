function displayCode(value) {
  const code = String(value).trim();
  if (!/^[A-Za-z0-9_-]{1,48}$/.test(code)) throw new Error('invalid_alias');
  return code;
}

function lookupKey(value) {
  return displayCode(value);
}

module.exports = { displayCode, lookupKey };
