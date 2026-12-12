const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

// The upstream v2.3.9 sources share one namespace when concatenated for their normal build.
const modules = [
  'lunr', 'utils', 'field_ref', 'set', 'idf', 'token', 'tokenizer', 'pipeline', 'vector',
  'stemmer', 'stop_word_filter', 'trimmer', 'token_set', 'token_set_builder', 'index',
  'builder', 'match_data', 'query', 'query_parse_error', 'query_lexer', 'query_parser',
];

const context = vm.createContext({ console });
for (const name of modules) {
  const file = path.join(__dirname, 'lib', name + '.js');
  vm.runInContext(fs.readFileSync(file, 'utf8'), context, { filename: file });
}
context.lunr.version = '2.3.9';
module.exports = context.lunr;
