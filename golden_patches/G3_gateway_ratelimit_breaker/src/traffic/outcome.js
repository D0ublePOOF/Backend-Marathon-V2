function register(row, response) {
  row.requests++;
  const delivery = response.locals.delivery;
  if (delivery) {
    row.admitted++;
    row.units += delivery.units;
    row.copies += delivery.copies;
    if (delivery.failed ?? (response.statusCode >= 500)) row.failures++;
  } else if (response.statusCode === 429) row.limited++;
  else if (response.statusCode === 503) row.open++;
  else row.invalid++;
}
module.exports = { register };
