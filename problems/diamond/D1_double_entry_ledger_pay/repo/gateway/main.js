const path = require('node:path');
const {Worker} = require('./worker');
const {listen} = require('./lines');
const {normalize} = require('./normalize');
const {CustomerView} = require('./customerView');

async function run(database) {
  if (!database) throw new Error('Provide the path to a clearing book');
  const store = new Worker(path.join(__dirname, '..', 'journal', 'runner.py'), database);
  const customers = new CustomerView(store);
  try {
    await listen(raw => customers.dispatch(normalize(raw)));
  } finally {
    store.close();
  }
}
run(process.argv[2]).catch(error => { console.error(error); process.exitCode = 1; });
