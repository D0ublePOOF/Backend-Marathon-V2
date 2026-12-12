const { spawn } = require('node:child_process');
const { createInterface } = require('node:readline');
const { build } = require('../tools/build');
class Channel {
  constructor(db) {
    this.pending = [];
    this.sequence = 0;
    this.p = spawn(process.env.BILLING_PYTHON || 'python', ['-B', '-X', 'utf8', process.env.BILLING_WORKER_ENTRY || 'hub/worker.py'], {windowsHide:true,
      env:{...process.env, BILLING_DB:db, BILLING_REGISTER:process.env.BILLING_REGISTER || build()}, stdio:['pipe','pipe','inherit']});
    createInterface({input:this.p.stdout}).on('line', line => {
      const job = this.pending.shift();
      if (job) { try { job.resolve(JSON.parse(line).reply); } catch(e) { job.reject(e); } }
    });
    const end = () => { this.closed = true; for (const job of this.pending.splice(0)) job.reject(Error('ledger offline')); };
    this.p.on('exit', end); this.p.on('error', end); this.p.stdin.on('error', end);
  }
  call(op, data) {
    if (this.closed) return Promise.reject(Error('ledger offline'));
    const sequence = String(++this.sequence);
    return new Promise((resolve,reject) => {
      this.pending.push({ resolve, reject });
      this.p.stdin.write(JSON.stringify({op,data,sequence}) + '\n');
    });
  }
  close() { this.p.stdin.end(); }
}
module.exports = { Channel };
