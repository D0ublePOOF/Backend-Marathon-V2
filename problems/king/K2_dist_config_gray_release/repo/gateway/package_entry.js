const {checkedPackage} = require('./package_validation');

function mountPackages(app, publish) {
  app.post('/:version/publish-package', async (req, res) => {
    const input = checkedPackage(req.params.version, req.body);
    if (input.status !== 200) return res.status(input.status).json(input.body);
    const reply = await publish(input.body);
    return res.status(reply.status).json(reply.body);
  });
}

module.exports = {mountPackages};
