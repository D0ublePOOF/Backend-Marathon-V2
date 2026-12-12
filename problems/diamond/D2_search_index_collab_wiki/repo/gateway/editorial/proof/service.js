const {editions} = require('../../../db/editorial/editions');
const {engines} = require('./engines');
const {makePatch} = require('./patch');
const {describe} = require('./sections');

function compare(db, request) {
  const {id,from,to,mode} = request;
  const [former,current] = editions(db,id,from,to);
  if (!former || !current) return [404, {error:'revision'}];
  const header = {id,from,to,mode};
  if (mode === 'patch') return [200,{...header,patch:makePatch(former,current)}];
  return [200,{...header, parts:describe(engines[mode](former.body,current.body))}];
}
module.exports = {compare};
