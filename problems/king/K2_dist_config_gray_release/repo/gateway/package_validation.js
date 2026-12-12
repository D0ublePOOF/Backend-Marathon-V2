const Ajv2020 = require('../vendor/ajv/dist/2020').default;
const contract = require('../catalog/schemas/release-package.json');
const legacy = new Map([
  ['v1', require('../catalog/wire/v1.json')],
  ['v2', require('../catalog/wire/v2.json')],
  ['v3', require('../catalog/wire/v3.json')],
]);

const ajv = new Ajv2020({strict: true});
const validate = ajv.compile(contract);

function checkedPackage(version, input) {
  const aliases = legacy.get(version);
  if (!aliases) return {status: 404, body: {error: 'version'}};
  if (!input || typeof input !== 'object' || Array.isArray(input)) {
    return {status: 422, body: {error: 'invalid_package'}};
  }
  const result = Object.create(null);
  for (const [key, value] of Object.entries(input)) {
    const field = Object.hasOwn(aliases, key) ? aliases[key] : key;
    if (Object.hasOwn(result, field)) return {status: 422, body: {error: 'invalid_package'}};
    result[field] = value;
  }
  if (!validate(result)) return {status: 422, body: {error: 'invalid_package'}};
  return {status: 200, body: result};
}

module.exports = {checkedPackage};
