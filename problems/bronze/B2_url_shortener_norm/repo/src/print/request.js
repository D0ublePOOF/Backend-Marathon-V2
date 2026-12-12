function proofRequest(packet, clock) {
  if (!packet || !Array.isArray(packet.codes) || packet.codes.length === 0) {
    throw new Error('invalid_codes');
  }
  const at = Object.hasOwn(packet, 'as_of') ? packet.as_of : clock();
  if (!Number.isSafeInteger(at)) throw new Error('invalid_time');
  return { codes: packet.codes, at };
}
module.exports = { proofRequest };
