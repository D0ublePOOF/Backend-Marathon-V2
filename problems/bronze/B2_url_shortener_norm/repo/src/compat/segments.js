const { decode } = require('node:querystring');

function routeAliases() {
  return ['/r/:code', '/go/:code'];
}

function pressedCard(body) {
  return typeof body === 'string' ? decode(body) : (body || {});
}
module.exports = { routeAliases, pressedCard };
