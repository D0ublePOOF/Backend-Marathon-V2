function identityParts(address) {
  return [address.protocol.toLowerCase(), address.hostname.toLowerCase(), address.port,
    address.pathname, address.search];
}
module.exports = { identityParts };

