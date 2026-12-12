function changes(book, packet, clock) {
  const rows = [];
  for (const item of packet.after) {
    const previous = packet.before.find(old => old.slot === item.slot);
    if (!previous || previous.code !== item.code) {
      rows.push({ slot: item.slot, action: previous ? 'replace' : 'add' });
    }
  }
  return { rows };
}
module.exports = { changes };
