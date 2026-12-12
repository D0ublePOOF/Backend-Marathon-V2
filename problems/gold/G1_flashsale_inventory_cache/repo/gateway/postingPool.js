const { Worker } = require('./worker');

function workerCount() {
  const configured = Number(process.env.STOCK_POSTING_WORKERS ?? 3);
  if (!Number.isInteger(configured) || configured < 1 || configured > 8) {
    throw new RangeError('Posting worker count must be between 1 and 8');
  }
  return configured;
}

class PostingPool {
  constructor(filename) {
    this.workers = Array.from({ length: workerCount() }, () => new Worker(filename));
  }
  execute(action, body) {
    const next = this.workers.reduce((a, b) => a.pending.length <= b.pending.length ? a : b);
    return next.execute(action, body);
  }
  close() {
    return Promise.all(this.workers.map(worker => worker.close()));
  }
}
module.exports = { PostingPool };
