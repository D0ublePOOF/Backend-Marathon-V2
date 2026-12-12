const { project, projectEvent } = require('./projection');

function stageView(db) {
  const find = db.prepare('SELECT * FROM handover_progress WHERE sku=? AND sheet=?');
  const events = db.prepare(`
    SELECT event.occurred_at, event.station, event.event, event.detail
    FROM handover_stage stage JOIN handover_event event ON event.plan=stage.sequence
    WHERE stage.sku=? AND stage.sheet=? ORDER BY event.sequence
  `);
  function lookup(sku, sheet) {
    const row = find.get(sku, sheet);
    if (!row) throw Object.assign(new Error('Unknown staged handover'), { status: 404 });
    return row;
  }
  return {
    read(sku, sheet) { return project(lookup(sku, sheet)); },
    history(sku, sheet) {
      lookup(sku, sheet);
      return events.all(sku, sheet).map(projectEvent);
    },
  };
}

module.exports = { stageView };
