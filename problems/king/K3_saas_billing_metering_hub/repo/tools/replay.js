const fs = require('node:fs');
async function run(base, path) {
  const tape = JSON.parse(fs.readFileSync(path, 'utf8'));
  const results = [];
  for (const op of tape.operations) {
    const res = await fetch(base + op.path, {method:'POST', headers:{'content-type':'application/json'},
      body: JSON.stringify(op.data)});
    results.push({status:res.status, result:await res.json()});
  }
  return results;
}
if (require.main === module) run(process.argv[2], process.argv[3]).then(r => console.log(JSON.stringify(r)));
module.exports = { run };
