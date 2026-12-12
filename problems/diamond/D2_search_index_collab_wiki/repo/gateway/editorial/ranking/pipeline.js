function apply(builder, lunr, policy) {
  if (policy.inflection === 'surface') {
    builder.pipeline.remove(lunr.stemmer);
    builder.searchPipeline.remove(lunr.stemmer);
  }
  if (policy.stopWords === 'keep') builder.pipeline.remove(lunr.stopWordFilter);
}
module.exports = {apply};
