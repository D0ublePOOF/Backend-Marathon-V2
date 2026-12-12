function actionSet(actions) {
  return [...new Set(actions)];
}
module.exports = { actionSet };

