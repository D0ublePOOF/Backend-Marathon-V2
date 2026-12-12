function settings(limit = {}, breaker = {}) {
  return [limit.maxWeight ?? 10, limit.windowMs ?? 10000, breaker.failureThreshold ?? 3,
    breaker.cooldownMs ?? 1000, breaker.halfOpenMaxProbes ?? 1, breaker.successThreshold ?? 2];
}
module.exports = { settings };
