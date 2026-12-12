const { empty, accumulate } = require('./fields');
const width = 1000, capacity = 6;
function tick(time) { return Math.floor(time / width) * width; }

function history() {
  const bins = new Map();
  function prune(start) {
    for (const key of bins.keys()) if (key < start - (capacity-1)*width) bins.delete(key);
  }
  function current(time, station) {
    const start = tick(time);
    prune(start);
    if (!bins.has(start)) bins.set(start, { web:empty(), print:empty() });
    return bins.get(start)[station];
  }
  function read(time, station, count) {
    const end = tick(time);
    prune(end);
    const rows = [];
    for (let start = end - (count-1)*width; start <= end; start += width) {
      const row = {start, ...empty()};
      const saved = bins.get(start);
      if (saved) {
        for (const desk of station === 'all' ? ['web','print'] : [station]) accumulate(row,saved[desk]);
      }
      rows.push(row);
    }
    return rows;
  }
  return { current, read };
}
module.exports = { width, history };
