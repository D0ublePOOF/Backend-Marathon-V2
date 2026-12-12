const { utcDay } = require('../domain/calendar');
const { reportDay } = require('../domain/report_day');
function record(book, code, now) {
  const daily = book.visits.get(code) || new Map();
  const day = reportDay(now) || utcDay(now);
  daily.set(day, (daily.get(day) || 0) + 1);
  book.visits.set(code, daily);
}
function totals(book, code) {
  const daily = Object.fromEntries(book.visits.get(code) || []);
  return { daily, clicks: Object.values(daily).reduce((a, b) => a + b, 0) };
}
module.exports = { record, totals };
