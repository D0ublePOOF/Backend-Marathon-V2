function quotaHeaders(res, left, waitMs) {
  res.set('X-RateLimit-Remaining', String(left));
  if (waitMs > 0) res.set('Retry-After', String(Math.ceil(waitMs / 1000)));
}

function readAdmission(reply) {
  const [decision, remaining, value] = reply;
  if (reply.length !== 3 || !/^\d+$/.test(remaining) || !/^\d+$/.test(value)) {
    throw new Error('invalid traffic decision');
  }
  switch (decision) {
    case 'SEND': return { decision, remaining, ticket: value, waitMs: 0 };
    case 'LIMIT': return { decision, remaining, waitMs: Number(value) };
    case 'OPEN': return { decision, remaining, waitMs: 0 };
    default: throw new Error('unknown traffic decision');
  }
}
function reject(res, decision, waitMs) {
  if (decision === 'LIMIT') return res.status(429).json({ error: 'RATE_LIMITED', retryAfterMs: waitMs });
  return res.status(503).json({ error: 'CIRCUIT_OPEN' });
}
module.exports = { quotaHeaders, readAdmission, reject };
