function clock() {
  const fixed = process.env.LINK_EDITION_TIME;
  return fixed ? () => Number(fixed) : Date.now;
}
module.exports = { clock };
