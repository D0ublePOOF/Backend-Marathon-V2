const { empty } = require('./fields');
const width = 1000;
function history() {
  const row = {start:0,...empty()};
  return {
    current(time) { row.start=time; return row; },
    read() { return [row]; },
  };
}
module.exports = { width, history };
