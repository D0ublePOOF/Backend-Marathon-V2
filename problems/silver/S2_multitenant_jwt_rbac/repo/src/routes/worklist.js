const { shiftNumber } = require('../bridge/shift_number');
const { atWork } = require('../services/worklist');

function worklist(routes, config) {
  for (const [path, paper] of [['/desk/worklist', false], ['/handset/v1/worklist', true]]) {
    routes.get(path, async (req, res, next) => {
      const shift = shiftNumber(req.query.shift);
      if (shift === null) return res.status(400).json({ error: 'invalid_shift' });
      try {
        const sheet = await atWork(config, req.actor, shift);
        if (!sheet) return res.status(404).json({ error: 'no_assignment' });
        if (!paper) return res.json(sheet);
        const rows = list => list.map(({ ticket, action }) => ({ ref: ticket, job: action }));
        return res.json({ slot: shift, todo: rows(sheet.ready), carry: rows(sheet.parked) });
      } catch (error) { next(error); }
    });
  }
}
module.exports = { worklist };
