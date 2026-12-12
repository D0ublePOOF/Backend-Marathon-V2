function register(row) {
  row.requests++;
  row.admitted++;
  row.copies++;
  row.units++;
}
module.exports = { register };
