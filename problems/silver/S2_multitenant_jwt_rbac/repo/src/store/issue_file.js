const fs = require('node:fs/promises');

async function issueFile(path) {
  const handle = await fs.open(path, 'r');
  try {
    return (await handle.readFile('utf8')).replace(/^\uFEFF/, '');
  } finally {
    await handle.close();
  }
}
module.exports = { issueFile };
