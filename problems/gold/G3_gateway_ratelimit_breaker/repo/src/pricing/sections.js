function group(rows) {
  const byOffice = new Map();
  for (const item of rows) {
    if (!byOffice.has(item.office)) byOffice.set(item.office, []);
    const { office, ...detail } = item;
    byOffice.get(office).push(detail);
  }
  return Array.from(byOffice, ([office, services]) => ({ office, services }));
}
module.exports = { group };
