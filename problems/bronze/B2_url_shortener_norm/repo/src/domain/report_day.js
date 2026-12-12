const { utcDay } = require('./calendar');
function reportDay(now) {
  return utcDay(Number(now));
}
module.exports = { reportDay };

