const { shiftNumber } = require('../bridge/shift_number');
const { shiftPreview } = require('../services/shift_preview');
const { mobileHandover } = require('../presentation/handover');

function handover(routes, config) {
  for (const [path, mobile] of [['/desk/handover', false], ['/handset/v1/handover', true]]) {
    routes.get(path, async (req, res, next) => {
      const shift = shiftNumber(req.query.shift);
      if (shift === null) return res.status(400).json({ error: 'invalid_shift' });
      try {
        const result = await shiftPreview(config, req.actor, shift);
        if (!result) return res.status(404).json({ error: 'no_assignment' });
        res.json(mobile ? mobileHandover(result) : result);
      } catch (error) { next(error); }
    });
  }
}
module.exports = { handover };
