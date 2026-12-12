const {InputError} = require('../validation');
const choices = new Set(['red','amber','green']);

function color(value) {
  if (!choices.has(value)) throw new InputError();
  return value;
}

function schedule(plan) {
  if (!Array.isArray(plan) || plan.length < 3 || plan.length > 9) throw new InputError();
  const colors = plan.map(color);
  if (new Set(colors).size !== choices.size) throw new InputError();
  return colors;
}

module.exports = {color, schedule};
