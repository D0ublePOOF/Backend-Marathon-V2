function wordExcerpt(body, policy) {
  const source = policy.layout === 'line' ? body.split(/\r?\n/, 1)[0] : body;
  const characters = [];
  for (const character of source) {
    if (characters.length === policy.excerpt) break;
    characters.push(character);
  }
  const text = characters.join('');
  return { text, truncated: text.length !== body.length };
}
module.exports = {wordExcerpt};
