const path = require('node:path');
function settings() {
  const key = process.env.DIRECTORY_SIGNING_KEY;
  if (!key) throw new Error('DIRECTORY_SIGNING_KEY is required');
  return { key, directory: process.env.DIRECTORY_SOURCE || path.resolve(__dirname, '../directory/handbook.json'),
    python: process.env.DIRECTORY_PYTHON || 'python', worker: path.resolve(__dirname, '../policy/reader.py') };
}
module.exports = { settings };
