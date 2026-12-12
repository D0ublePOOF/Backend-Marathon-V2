const { reject } = require('./forms');
const terminal = new Set(['done','failed','expired','void','stranded']);

function view(job) {
  return {job:job.ref, desk:job.desk, total:job.copies.length,
    delivered:job.delivered, billed:job.billed, state:job.state};
}

class Book {
  constructor() {
    this.jobs = new Map();
    this.runReceipts = new Map();
    this.active = null;
  }

  refresh(now) {
    // Predecessors have already been filed, so their states settle first.
    for (const job of this.jobs.values()) {
      if (job.state === 'running' || terminal.has(job.state)) continue;
      if (job.end <= now) {
        job.state = 'expired';
        continue;
      }
      const impossible = job.requires.some(group => group.every(ref => {
        const state = this.jobs.get(ref).state;
        return terminal.has(state) && state !== 'done';
      }));
      if (impossible) job.state = 'stranded';
    }
  }

  file(form, legacy, quote, now) {
    const previous = this.jobs.get(form.ref);
    if (previous) {
      if (previous.key !== form.key) reject(409,'CHANGED_JOB');
      return previous.deposit;
    }
    for (const group of form.requires) {
      if (group.some(ref => !this.jobs.has(ref))) reject(409,'UNKNOWN_PREDECESSOR');
    }
    const copies = [];
    for (const row of quote()) {
      for (let i=0; i<row.quantity; i++) copies.push({service:row.service, path:row.path, weight:row.weight});
    }
    const job = {...form, desk:legacy ? 'print' : 'web', legacy, copies, delivered:0, billed:0, state:'queued'};
    this.jobs.set(form.ref,job);
    this.refresh(now);
    job.deposit = view(job);
    return job.deposit;
  }

  get(ref) {
    const job = this.jobs.get(ref);
    if (!job) reject(404,'NO_JOB');
    return job;
  }

  void(ref) {
    const job = this.get(ref);
    if (job.state === 'queued') job.state = 'void';
    else if (job.state !== 'void') reject(409,'CANNOT_VOID');
    return view(job);
  }

  next(now, budget) {
    let first = null;
    for (const job of this.jobs.values()) {
      if (job.state !== 'queued' && job.state !== 'partial') continue;
      if (job.start > now || job.copies[job.delivered].weight > budget) continue;
      if (job.requires.some(group => !group.some(ref => this.jobs.get(ref).state === 'done'))) continue;
      if (!first || job.end < first.end) first = job;
    }
    return first;
  }
}
module.exports = { Book, view };
