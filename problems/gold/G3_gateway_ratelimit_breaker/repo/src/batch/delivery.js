async function deliver(channel, upstream, req, rows, booking, clock) {
  const lines = [];
  for (const [index, row] of rows.entries()) {
    const statuses = [];
    for (let i = 0; i < row.quantity; i++) {
      const reply = await upstream(row.path, req);
      statuses.push(reply.status);
      await channel.ask(['F', booking.tickets[index], clock(), reply.status]);
    }
    lines.push({ service: row.service, statuses });
  }
  return lines;
}
module.exports = { deliver };
