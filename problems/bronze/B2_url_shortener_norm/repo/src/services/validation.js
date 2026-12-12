function validateLinkInput(input) {
  if (!input || typeof input.target !== 'string' || !input.target.trim()) throw new Error('invalid_target');
  return input;
}
module.exports = { validateLinkInput };

