const { permitted } = require('../routes/action_code');
function actionReply(directory, code) {
  const allowed = permitted(directory.live, code);
  return { status: allowed ? 200 : 403, body: { available: allowed } };
}
module.exports = { actionReply };
