const {InputError} = require('../validation');
const names = ['red','amber','green'];

function limits(data) {
  if (!data || typeof data !== 'object' || Array.isArray(data) || Object.keys(data).length !== names.length) {
    throw new InputError();
  }
  return Object.fromEntries(names.map(name => {
    const value = data[name];
    if (!Object.hasOwn(data, name) || !Number.isSafeInteger(value) || value < 0 || value > 100000) throw new InputError();
    return [name, value];
  }));
}

module.exports = {limits};
