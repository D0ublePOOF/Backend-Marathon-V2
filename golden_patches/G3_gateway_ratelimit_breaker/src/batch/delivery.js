const { dispatch } = require('../proxy/delivery');

async function deliver(channel, upstream, req, rows, booking, clock, timeoutMs, legacy) {
  const station = legacy ? 'print' : 'web';
  const lines = await Promise.all(rows.map(async row => {
    const context = { route: row.path, station };
    const replies = await Promise.all(Array.from({ length: row.quantity }, () => dispatch(upstream, context, req, timeoutMs)));
    return { service: row.service, statuses: replies.map(reply => reply.status) };
  }));
  const failed = lines.some(row => row.statuses.some(status => status >= 500));
  const receipt = await channel.ask(['F', booking.ticket, clock(), failed ? 502 : 200]);
  if (receipt.length !== 1 || receipt[0] !== 'OK') throw new Error('invalid batch receipt');
  return lines;
}
module.exports = { deliver };
