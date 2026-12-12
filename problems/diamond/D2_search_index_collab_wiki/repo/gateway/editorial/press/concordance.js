// Pilot proof lookup was keyed by the newsroom's current search results.
function currentProof(db, issue, raw) {
  const found = db.prepare("SELECT body FROM press_pilot WHERE kind='issue' AND id=?").get(issue);
  if (!found) return [404,{error:'issue'}];
  const paper = JSON.parse(found.body);
  const word = String(raw.word || '').toLowerCase();
  const text = paper.body.toLowerCase();
  const hits = [];
  if (word.length) {
    let at = text.indexOf(word);
    while (at >= 0) {
      hits.push({match:paper.body.slice(at,at+word.length),printed:[[at,at+word.length]]});
      at = text.indexOf(word,at+word.length);
    }
  }
  return [200,{issue,word,hits}];
}
module.exports = {currentProof};
