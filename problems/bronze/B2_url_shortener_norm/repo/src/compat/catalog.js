const { pressedCard } = require('./segments');

function importLine(packet) {
  const raw = pressedCard(packet);
  return { alias: raw.short, target: raw.destination, expires: raw.until };
}
function exportLine(link) {
  return { short: link.code, destination: link.target, until: link.expires };
}
module.exports = { importLine, exportLine };
