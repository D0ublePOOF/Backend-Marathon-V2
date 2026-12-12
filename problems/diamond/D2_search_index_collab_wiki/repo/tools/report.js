const fs = require('node:fs');
const { DatabaseSync } = require('node:sqlite');
const [file, name] = process.argv.slice(2);
if (!fs.readdirSync('reports').includes(name + '.sql')) throw new Error('Unknown press report');
const db = new DatabaseSync(file, { readOnly: true });
console.log(JSON.stringify(db.prepare(fs.readFileSync('reports/' + name + '.sql', 'utf8')).all()));
db.close();
