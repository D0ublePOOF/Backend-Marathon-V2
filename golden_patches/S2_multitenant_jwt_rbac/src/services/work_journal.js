const paperKinds = { O: 'open', T: 'handover', C: 'close', R: 'reopen' };

function fromPaper(row) {
  return { shift: row.slot, number: row.seq, ticket: row.ref, kind: paperKinds[row.op],
    owner: row.staff, action: row.job };
}

function assignmentsAt(branch, shift, employee) {
  const records = [...(branch.work_log || []), ...(branch.paper_orders || []).map(fromPaper)];
  records.sort((left, right) => left.shift - right.shift || left.number - right.number);
  const tickets = new Map();
  let previous;
  for (const record of records) {
    if (record.shift > shift) break;
    if (previous && previous.shift === record.shift && previous.number === record.number) continue;
    previous = record;
    const item = tickets.get(record.ticket);
    if (!item) {
      if (record.kind === 'open') {
        tickets.set(record.ticket, { ticket: record.ticket, action: record.action, owner: record.owner, open: true });
      }
    } else if (record.kind === 'handover' && item.open) {
      item.owner = record.owner;
    } else if (record.kind === 'close') {
      item.open = false;
    } else if (record.kind === 'reopen') {
      item.open = true;
    }
  }
  return [...tickets.values()].filter(item => item.open && item.owner === employee);
}
module.exports = { assignmentsAt };
