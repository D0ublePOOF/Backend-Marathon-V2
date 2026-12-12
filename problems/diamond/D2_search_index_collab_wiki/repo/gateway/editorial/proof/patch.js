const {diff} = require('./engines');

function makePatch(former, current) {
  const patch = diff.createTwoFilesPatch(`edition-${former.rev}`, `edition-${current.rev}`,
    former.body, current.body, undefined, undefined, {context: 3});
  const restored = diff.applyPatch(former.body, patch);
  if (restored !== current.body) throw new Error('The print proof does not reproduce the selected edition');
  return patch;
}
module.exports = {makePatch};
