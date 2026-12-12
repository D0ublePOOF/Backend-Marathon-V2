const { createGateway } = require('./app');
const filename = process.argv[2];
if (!filename) throw new Error('Usage: node gateway/server.js <stock database>');
const gateway = createGateway(filename);
const server = gateway.app.listen(0, '127.0.0.1', () => {
  process.stdout.write(JSON.stringify({ port: server.address().port }) + '\n');
});
function shutdown() {
  server.close(() => gateway.close());
  server.closeAllConnections();
}
process.stdin.resume();
process.stdin.once('end', shutdown);
process.once('SIGTERM', shutdown);
