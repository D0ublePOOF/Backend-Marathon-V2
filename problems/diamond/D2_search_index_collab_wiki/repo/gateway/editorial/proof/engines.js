const diff = require('../../../vendor/jsdiff/lib');

const engines = {
  words: diff.diffWordsWithSpace,
  lines: diff.diffLines,
  sentences: diff.diffSentences,
  characters: (left, right) => diff.diffArrays(Array.from(left), Array.from(right)),
};

module.exports = { engines, diff };
