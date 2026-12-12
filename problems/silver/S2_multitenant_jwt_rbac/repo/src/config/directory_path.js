const path = require('node:path');
function directoryPath(env, base) {
  return env.DIRECTORY_SOURCE || path.resolve(base, '../directory/handbook.json');
}
module.exports = { directoryPath };

