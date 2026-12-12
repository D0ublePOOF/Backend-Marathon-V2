function project(row) {
  return {
    sku: row.sku, sheet: row.sheet, revision: row.proposed_revision,
    state: row.state, station: row.station, created_at: row.created_at,
    expires_at: row.deadline, classified_at: row.classified_at,
    confirmation: row.result === null ? null : JSON.parse(row.result),
    events: row.event_count,
  };
}

function projectEvent(row) {
  return {
    at: row.occurred_at, by: row.station, event: row.event,
    detail: row.detail === null ? null : JSON.parse(row.detail),
  };
}

module.exports = { project, projectEvent };
