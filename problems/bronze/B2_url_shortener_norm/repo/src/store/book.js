function createBook() {
  return { sequence: 100, links: new Map(), primary: new Map(), visits: new Map() };
}
module.exports = { createBook };
