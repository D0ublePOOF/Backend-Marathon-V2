function digest(value) {
  if (typeof value !== 'string' || !/^[a-f0-9]{64}$/.test(value)) throw new Error('invalid count seal');
  return value;
}
module.exports = {digest};
