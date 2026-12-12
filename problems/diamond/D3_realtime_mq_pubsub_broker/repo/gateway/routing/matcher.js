function matches(pattern, topic) {
  const route = pattern.split('.');
  const parts = topic.split('.');
  for (let i = 0; i < route.length; i++) {
    if (route[i] === '#') return true;
    if (route[i] === '*' && i === route.length - 1) return i < parts.length;
    if (i >= parts.length || (route[i] !== '*' && route[i] !== parts[i])) return false;
  }
  return route.length === parts.length;
}
module.exports = {matches};
