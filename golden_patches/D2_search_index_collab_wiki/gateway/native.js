const { execFileSync } = require('node:child_process');
const { decodeNativeOutput } = require('./native_frame');

class NativeIndexError extends Error {}

function run(binary, text, revision, dialect) {
  try {
    const result = execFileSync(binary, ['--recovery', String(revision), dialect], {
      input: text, encoding: 'utf8', timeout: 2200, windowsHide: true,
    });
    return decodeNativeOutput(result, text, revision, dialect);
  } catch (err) {
    throw new NativeIndexError('The concordance process did not return a valid edition', { cause: err });
  }
}

function indexBody(binary, text) {
  return run(binary, text, 0, 'byte');
}

function indexRecovery(binary, text, revision, dialect) {
  return run(binary, text, revision, dialect);
}

module.exports = { indexBody, indexRecovery, NativeIndexError };
