function planPacket(profile, data) {
  if (data === null || typeof data !== 'object' || Array.isArray(data)) return null;
  const fields = profile.fields;
  const doc = data[fields.id];
  const rev = data[fields.rev];
  const ticket = data.ticket;
  if (typeof doc !== 'string' || !doc.length || !doc.isWellFormed()) return null;
  if (!Number.isSafeInteger(rev) || rev < 1) return null;
  if (typeof ticket !== 'string' || !ticket.length || ticket.length > 128 || !ticket.isWellFormed()) return null;
  const dialect = profile.unit === 'byte' ? 'byte' : 'scalar';
  return { doc, rev, ticket, dialect };
}

function reply({ ticket, doc, rev, state, dialect }) {
  return { ticket, doc, rev, state, coordinates: dialect === 'byte' ? 'octets' : 'characters' };
}

module.exports = { planPacket, reply };
