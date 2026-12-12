const { tariffDesk } = require('./tariffDesk');
const { reserve } = require('../batch/admission');
const { deliver } = require('../batch/delivery');

function makeSpool({ tariffs, rates, channel, upstream, now, timeout, post }) {
  const books = new Map();
  const desk = tariffDesk(tariffs, rates);
  function tickets(key) {
    if (!books.has(key)) books.set(key, new Map());
    return books.get(key);
  }
  function view(job) {
    return { job: job.name, desk: job.legacy ? 'print' : 'web', total: job.total,
      state: job.state, delivered: job.delivered, billed: job.billed };
  }
  return {
    deposit(key, req, legacy) {
      const name = legacy ? req.body.ticket : req.body.job;
      const rows = desk.rowsFor(req.body, legacy);
      if (!name || !rows) return [400, {error:'INVALID_FORM'}];
      const saved = tickets(key).get(name);
      if (saved) return [200, view(saved)];
      const total = rows.reduce((n,r) => n + r.quantity, 0);
      const job = { name, rows, legacy, total, state:'queued', delivered:0, billed:0 };
      tickets(key).set(name, job);
      return [200, view(job)];
    },
    read(key, req) {
      const job = tickets(key).get(req.params.ref);
      return job ? [200, view(job)] : [404, {error:'NO_JOB'}];
    },
    void(key, req) {
      const job = tickets(key).get(req.body.job);
      if (!job) return [404, {error:'NO_JOB'}];
      job.state = 'void';
      return [200, view(job)];
    },
    async run(key, req, legacy) {
      const sheet = req.body.sheet;
      const job = [...tickets(key).values()].find(candidate => candidate.state === 'queued');
      if (!job) return [200, { sheet, idle:true }];
      const quoted = desk.priced(job.rows, req, legacy, now());
      const booking = await reserve(channel, key, now, quoted);
      if (booking.decision !== 'SEND') return [429, {error:'QUOTA',retryAfterMs:booking.waitMs}];
      const lines = await deliver(channel,upstream,req,quoted,booking,now,timeout,legacy);
      const codes = lines.flatMap(row => row.statuses);
      job.state = 'done';
      job.billed = quoted.reduce((n,r) => n + r.quantity * r.weight, 0);
      job.delivered = codes.length;
      post(legacy ? 'print' : 'web',job.billed,codes);
      return [200, {sheet, job:job.name, desk:legacy ? 'print' : 'web',
        offset:0,count:codes.length,units:job.billed,codes,state:job.state}];
    },
  };
}
module.exports = { makeSpool };
