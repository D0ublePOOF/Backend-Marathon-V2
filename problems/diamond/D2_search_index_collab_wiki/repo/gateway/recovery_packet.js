function planPacket(profile, data) {
  const { id, rev } = profile.fields;
  const doc = data[id], revision = data[rev], ticket = data.ticket;
  if (typeof doc !== 'string' || !doc || !Number.isSafeInteger(revision) || revision < 1 || typeof ticket !== 'string' || !ticket) return null;
  // Retired press consoles always reported character positions.
  return { doc, rev: revision, ticket, dialect: 'scalar' };
}
function reply({ ticket, doc, rev, state, dialect }) {
  return { ticket, doc, rev, state, coordinates: dialect === 'byte' ? 'octets' : 'characters' };
}
module.exports = { planPacket, reply };
