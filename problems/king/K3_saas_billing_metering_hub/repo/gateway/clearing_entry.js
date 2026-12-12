function mountClearing(app, channel) {
  app.post('/clearing/:version/:op', async (req, res, next) => {
    try {
      const [status, result] = await channel.call('clearing_' + req.params.op, req.body);
      res.status(status).json(result);
    } catch (error) { next(error); }
  });
}
module.exports = { mountClearing };
