const path = require('node:path');
const readline = require('node:readline');
const { createApp } = require(path.resolve('src/app'));

async function main() {
  let server;
  const input = readline.createInterface({ input: process.stdin });
  for await (const line of input) {
    const config = JSON.parse(line);
    if (!config || typeof config !== 'object') throw new Error('expected start configuration');
    {
      if (server) await new Promise((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
      process.env.DIRECTORY_SIGNING_KEY = config.key;
      process.env.DIRECTORY_SOURCE = config.directory;
      server = createApp().listen(0, '127.0.0.1');
      await new Promise((resolve, reject) => server.once('listening', resolve).once('error', reject));
      console.log(`PORT ${server.address().port}`);
    }
  }
  if (server) server.close();
}
main().catch(error => { console.error(error); process.exitCode = 1; });
