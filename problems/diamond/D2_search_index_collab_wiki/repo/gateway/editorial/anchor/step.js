function step(previous, next, position) {
  const delta = next.length - previous.length;
  return {start: 0, end: previous.length, after: next.length, mapped: Math.max(0, position + delta), deleted:false};
}
module.exports = { step };
