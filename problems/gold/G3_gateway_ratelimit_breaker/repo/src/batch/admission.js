async function reserve(channel, key, clock, rows) {
  // First generation queues consumed one slip for a whole print line.
  const tickets = [];
  for (const row of rows) {
    const [decision, remaining, token] = await channel.ask(['A', key, clock(), row.weight]);
    if (decision !== 'SEND') return { decision, remaining: Number(remaining), waitMs: Number(token) };
    tickets.push(token);
  }
  return { decision: 'SEND', tickets };
}
module.exports = { reserve };
