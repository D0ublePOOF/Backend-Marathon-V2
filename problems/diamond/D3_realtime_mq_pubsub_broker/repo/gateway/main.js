const path = require('node:path');
const {Worker} = require('./worker');
const {listen} = require('./lines');
const {decode} = require('./commands');
const {RouteTable} = require('./routing/routeTable');

async function start(database) {
  if (!database) throw new Error('Pass the relay spool path');
  const journal = new Worker(path.join(__dirname, '..', 'relay', 'runner.py'), database);
  const routes = new RouteTable(journal);
  try {
    await listen(command => routes.dispatch(decode(command)));
  } finally {
    journal.close();
  }
}
start(process.argv[2]).catch(err => { console.error(err); process.exitCode = 1; });
