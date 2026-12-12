function paging(value, filtered) {
  const result = {after:Number(value.after)||0,limit:Number(value.limit)||25};
  if (filtered) result.state = value.state || 'any';
  return result;
}
module.exports = { paging };
