const readline = require('node:readline');
const {InputError} = require('./validation');

async function listen(handle) {
  const lines = readline.createInterface({input: process.stdin, crlfDelay: Infinity});
  for await (const line of lines) {
    let result;
    try {
      const request = JSON.parse(line);
      if (!request || typeof request !== 'object' || Array.isArray(request)) throw new InputError();
      result = await handle(request);
    } catch (err) {
      if (!(err instanceof SyntaxError || err instanceof InputError)) throw err;
      result = {ok: false, code: 'INVALID'};
    }
    process.stdout.write(JSON.stringify(result) + '\n');
  }
}

module.exports = {listen};
