function mountTrust(app, channel) {
  app.post('/trust/:version/:op', async (req,res,next) => {
    try {
      const [status, reply] = await channel.call('trust_'+req.params.op, req.body);
      res.status(status).json(reply);
    } catch (error) { next(error); }
  });
}
module.exports = {mountTrust};
