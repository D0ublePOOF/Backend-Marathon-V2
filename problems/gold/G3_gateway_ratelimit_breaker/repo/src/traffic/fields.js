const fields = ['requests','admitted','copies','units','failures','limited','open','invalid'];
function empty() { return Object.fromEntries(fields.map(key => [key,0])); }
function accumulate(target, source) {
  for (const key of fields) target[key] += source[key];
  return target;
}
module.exports = { fields, empty, accumulate };
