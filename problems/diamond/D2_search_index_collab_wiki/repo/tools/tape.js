const fs = require('node:fs');
async function replay(base, file) {
  const tape = JSON.parse(fs.readFileSync(file, 'utf8'));
  const replies = [];
  for (const packet of tape) {
    const response = await fetch(base + '/write/' + packet.desk, { method: 'POST',
      headers: {'content-type': 'application/json'}, body: JSON.stringify(packet.data) });
    replies.push({ status: response.status, receipt: await response.json() });
  }
  return replies;
}
if (require.main === module) replay(process.argv[2], process.argv[3]).then(r => console.log(JSON.stringify(r)));
module.exports = { replay };
