const fs = require('node:fs');
const [book, tenant, ...rows] = process.argv.slice(2);
const packet = JSON.parse(fs.readFileSync(book, 'utf8'));
const members = new Map(packet.tenants[tenant].members.map(m => [m.user, m]));
for (const row of rows) {
  const entry = JSON.parse(fs.readFileSync(row, 'utf8'));
  members.set(entry.user, entry);
}
packet.tenants[tenant].members = [...members.values()];
packet.roster++;
process.stdout.write(JSON.stringify(packet, null, 2));
