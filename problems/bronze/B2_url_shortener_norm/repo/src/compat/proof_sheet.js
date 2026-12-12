function fromSheet(sheet) {
  if (!sheet || typeof sheet.cards !== 'string') throw new Error('invalid_cards');
  const packet = { codes: sheet.cards.split(',') };
  if (Object.hasOwn(sheet, 'millis')) {
    if (typeof sheet.millis !== 'string' || !/^-?[0-9]+$/.test(sheet.millis)) {
      throw new Error('invalid_millis');
    }
    packet.as_of = Number(sheet.millis);
  }
  return packet;
}
function toSheet(proof) {
  return {
    cards: proof.rows.map(row => ({ short: row.code, result: row.state, destination: row.target })),
    totals: proof.totals,
  };
}
module.exports = { fromSheet, toSheet };
