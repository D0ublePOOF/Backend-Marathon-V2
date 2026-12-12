const { spawn } = require('node:child_process');
const { createInterface } = require('node:readline');
const { build } = require('../tools/build');

class Channel {
  constructor(db) {
    this.db = db;
    this.register = process.env.BILLING_REGISTER || build();
    this.sequence = 0n;
    this.closed = false;
    this.session = null;
  }

  start() {
    const child = spawn(process.env.BILLING_PYTHON || 'python', ['-B', '-X', 'utf8', process.env.BILLING_WORKER_ENTRY || 'hub/worker.py'], {
      windowsHide: true,
      env: {...process.env, BILLING_DB: this.db, BILLING_REGISTER: this.register},
      stdio: ['pipe', 'pipe', 'inherit'],
    });
    const session = {child, jobs: new Map()};
    createInterface({input: child.stdout}).on('line', line => {
      if (session !== this.session) return;
      let frame;
      try { frame = JSON.parse(line); } catch (_) { this.finish(session); return; }
      if (!frame || !Array.isArray(frame.reply) || frame.reply.length !== 3 ||
          !session.jobs.has(frame.sequence)) { this.finish(session); return; }
      const job = session.jobs.get(frame.sequence);
      session.jobs.delete(frame.sequence);
      clearTimeout(job.timeout);
      job.resolve(frame.reply);
    });
    const end = () => this.finish(session);
    child.on('exit', end);
    child.on('error', end);
    child.stdin.on('error', end);
    this.session = session;
    return session;
  }

  finish(session) {
    if (this.session === session) this.session = null;
    if (session.child.exitCode === null && session.child.signalCode === null) session.child.kill();
    for (const job of session.jobs.values()) {
      clearTimeout(job.timeout);
      job.reject(new Error('ledger unavailable'));
    }
    session.jobs.clear();
  }

  call(op, data) {
    if (this.closed) return Promise.reject(new Error('ledger offline'));
    const session = this.session || this.start();
    const sequence = String(++this.sequence);
    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => this.finish(session), 2800);
      session.jobs.set(sequence, {resolve, reject, timeout});
      session.child.stdin.write(JSON.stringify({op, data, sequence}) + '\n', error => {
        if (error) this.finish(session);
      });
    });
  }

  close() {
    this.closed = true;
    if (this.session) this.session.child.stdin.end();
  }
}
module.exports = { Channel };
