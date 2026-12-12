const {spawn} = require('node:child_process');
const {createInterface} = require('node:readline');

class Worker {
  constructor() {
    this.sequence = 0;
    this.pending = new Map();
    this.child = spawn(process.env.PYTHON_EXE || 'python', ['-u', '-m', 'core.worker'], {
      stdio: ['pipe', 'pipe', 'inherit'], windowsHide: true,
      env: {...process.env, PYTHONIOENCODING: 'utf-8'},
    });
    createInterface({input: this.child.stdout}).on('line', line => {
      const reply = JSON.parse(line);
      const callback = this.pending.get(reply.sequence);
      if (callback) {
        this.pending.delete(reply.sequence);
        callback(reply);
      }
    });
    this.child.on('exit', () => {
      for (const finish of this.pending.values()) finish({status: 503, body: {error: 'worker_offline'}});
      this.pending.clear();
    });
  }

  request(action, body) {
    if (this.child.exitCode !== null) return Promise.resolve({status: 503, body: {error: 'worker_offline'}});
    const sequence = ++this.sequence;
    return new Promise(resolve => {
      this.pending.set(sequence, resolve);
      this.child.stdin.write(JSON.stringify({sequence, action, body}) + '\n');
    });
  }

  close() { this.child.stdin.end(); }
}

module.exports = {Worker};
