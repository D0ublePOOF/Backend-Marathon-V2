const express = require('express');
const {Worker} = require('./pipe');
const {translate} = require('./translate');
const {route} = require('./projection');
const {responseTag} = require('./recordTag');

const worker = new Worker();
const app = express();
app.disable('x-powered-by');
app.use(express.json({limit: '96kb'}));
app.get('/health', async (_req, res) => {
  const reply = await worker.request('health', {});
  res.status(reply.status).json(reply.body);
});
app.post('/:version/:action', async (req, res) => {
  try {
    const body = translate(req.params.version, req.params.action, req.body);
    const reply = await route(worker, req.params.action, body);
    const etag = responseTag(req.params.action, reply);
    if (etag) res.setHeader('ETag', etag);
    res.status(reply.status).json(reply.body);
  } catch (err) {
    const action = req.params.action;
    const claim = action.startsWith('recall-') || (action === 'report' &&
      ['recall_reserve', 'recall_postings'].includes(req.body?.report));
    const reply = claim ? {error: 'invalid_request'} : {error: 'invalid_request', message: err.message};
    res.status(400).json(reply);
  }
});

const server = app.listen(Number(process.env.PORT || 0), '127.0.0.1', () => {
  process.stdout.write(JSON.stringify({port: server.address().port}) + '\n');
});
process.stdin.resume();
process.stdin.on('end', () => {
  worker.close();
  server.close();
  server.closeAllConnections();
});
