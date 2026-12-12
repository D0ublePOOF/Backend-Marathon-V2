const { statement } = require('./query');

function page(db, ticket, offset, count) {
  return statement(db, 'page').all({ ticket, offset, count });
}

function item(db, ticket, doc) {
  return statement(db, 'item').get({ ticket, doc });
}

function candidates(db, request) {
  return statement(db, 'candidates').all(request);
}

function lease(db, request) {
  return statement(db, 'lease').run(request).changes === 1;
}

function finish(db, request) {
  return statement(db, 'finish').run(request).changes === 1;
}

module.exports = { page, item, candidates, lease, finish };
