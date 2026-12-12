const { spawn } = require('node:child_process');
const readline = require('node:readline');

class Worker {
  constructor(filename) {
    this.pending = [];
    this.error = null;
    this.child = spawn(process.env.STOCK_PYTHON || 'python', ['-B', '-m', 'app.main', filename], {
      windowsHide: true, stdio: ['pipe', 'pipe', 'inherit'],
      env: { ...process.env, PYTHONIOENCODING: 'utf-8' }
    });
    const output = readline.createInterface({ input: this.child.stdout });
    this.closed = new Promise(resolve => this.child.once('close', resolve));
    output.on('line', line => {
      const promise = this.pending.shift();
      if (!promise) return;
      try { promise.resolve(JSON.parse(line)); }
      catch (error) { promise.reject(error); }
    });
    const stop = error => {
      this.error = error;
      for (const promise of this.pending.splice(0)) promise.reject(error);
    };
    this.child.on('error', stop);
    this.child.stdin.on('error', stop);
    this.child.once('exit', code => stop(new Error('Posting process exited: ' + code)));
  }

  execute(action, body) {
    if (this.error) return Promise.reject(this.error);
    return new Promise((resolve, reject) => {
      this.pending.push({ resolve, reject });
      this.child.stdin.write(JSON.stringify({ action, body }) + '\n');
    });
  }

  close() {
    this.child.stdin.end();
    return this.closed;
  }
}
module.exports = { Worker };
