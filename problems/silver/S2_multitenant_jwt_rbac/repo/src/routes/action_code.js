function permitted(actions, requested) {
  return actions.includes(requested);
}
module.exports = { permitted };

