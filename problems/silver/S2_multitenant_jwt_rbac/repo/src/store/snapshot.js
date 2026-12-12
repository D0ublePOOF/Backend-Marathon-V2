const { issueFile } = require('./issue_file');
async function current(file) {
  return JSON.parse(await issueFile(file));
}
module.exports = { current };
