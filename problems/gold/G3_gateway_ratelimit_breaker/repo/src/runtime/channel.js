const { spawn } = require('node:child_process');
const { createInterface } = require('node:readline');
const { compile } = require('./build');

class Channel {
  constructor(settings) {
    this.worker = spawn(compile(), settings.map(String), { stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true });
    this.mode = 'negotiating';
    this.sequence = 0;
    this.waiters = new Map();
    this.legacyIds = [];
    const lines = createInterface({ input: this.worker.stdout });
    lines.on('line', line => this.receive(line));
    this.worker.on('exit', () => this.stop(new Error('traffic worker stopped')));
    this.worker.on('error', error => this.stop(error));
    this.worker.stdin.on('error', error => this.stop(error));
    this.handshake = setTimeout(() => this.stop(new Error('traffic worker did not identify its protocol')), 2500);
    this.worker.stdin.write('V\n');
  }

  receive(line) {
    if (this.mode === 'negotiating') {
      clearTimeout(this.handshake);
      if (line !== 'WIRE 2' && line !== 'ERROR') {
        this.stop(new Error('traffic worker announced an unsupported protocol'));
        return;
      }
      this.mode = line === 'WIRE 2' ? 'framed' : 'legacy';
      for (const [id, job] of this.waiters) this.write(id, job);
      return;
    }
    if (this.mode === 'legacy') {
      const id = this.legacyIds.shift();
      this.complete(id, line);
      return;
    }
    const split = line.indexOf('|');
    if (split > 0) this.complete(line.slice(0, split), line.slice(split + 1));
  }

  complete(id, line) {
    const job = this.waiters.get(id);
    if (!job) return;
    clearTimeout(job.timer);
    this.waiters.delete(id);
    if (line === 'ERROR') job.reject(new Error('traffic worker rejected the command'));
    else job.resolve(line.split(' '));
  }

  write(id, job) {
    if (this.mode === 'legacy') this.legacyIds.push(id);
    const prefix = this.mode === 'framed' ? `${id}|` : '';
    this.worker.stdin.write(`${prefix}${job.command}\n`, error => {
      if (error) this.stop(error);
    });
  }

  ask(fields, timeoutMs = 2400) {
    if (this.closed) return Promise.reject(new Error('traffic worker unavailable'));
    if (this.waiters.size >= 4096 || this.legacyIds.length >= 4096) {
      return Promise.reject(new Error('traffic worker queue is full'));
    }
    return new Promise((resolve, reject) => {
      const id = String(++this.sequence);
      const timer = setTimeout(() => {
        this.waiters.delete(id);
        reject(new Error('traffic worker request timed out'));
      }, timeoutMs);
      const job = { resolve, reject, timer, command: fields.join(' ') };
      this.waiters.set(id, job);
      if (this.mode !== 'negotiating') this.write(id, job);
    });
  }

  stop(error) {
    if (this.closed) return;
    this.closed = true;
    clearTimeout(this.handshake);
    for (const job of this.waiters.values()) {
      clearTimeout(job.timer);
      job.reject(error);
    }
    this.waiters.clear();
    this.legacyIds = [];
    if (!this.worker.stdin.destroyed) this.worker.stdin.end();
  }

  close() { this.stop(new Error('traffic worker closed')); }
}
function decodeStatus(reply) {
  const [circuitState, rawFailures] = reply;
  if (reply.length !== 2 || !['CLOSED', 'OPEN', 'HALF_OPEN'].includes(circuitState) || !/^\d+$/.test(rawFailures)) {
    throw new Error('invalid traffic status');
  }
  return { circuitState, failures: Number(rawFailures) };
}
module.exports = { Channel, decodeStatus };
