function orderedQuery(searchParams) {
  const query = new URLSearchParams(searchParams);
  query.sort();
  return query.toString();
}
module.exports = { orderedQuery };

