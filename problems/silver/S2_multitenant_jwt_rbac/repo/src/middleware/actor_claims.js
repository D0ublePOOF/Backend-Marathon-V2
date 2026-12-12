function actor(claims) {
  return { user: claims.sub, tenant: claims.tenant };
}
module.exports = { actor };

