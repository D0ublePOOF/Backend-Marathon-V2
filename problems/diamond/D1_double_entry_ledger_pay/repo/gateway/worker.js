const {spawn} = require('node:child_process');
const readline = require('node:readline');

class Worker {
  constructor(program, database) {
    this.pending = [];
    this.closed = false;
    this.child = spawn(process.env.PYTHON || 'python', ['-u', program, database], {
      stdio: ['pipe', 'pipe', 'inherit'],
      env: {...process.env, PYTHONIOENCODING: 'utf-8', PYTHONDONTWRITEBYTECODE: '1'},
      windowsHide: true
    });
    this.child.stdin.on('error', err => this.stop(err));
    readline.createInterface({input: this.child.stdout}).on('line', line => {
      const call = this.pending.shift();
      if (!call) return;
      try { call.resolve(JSON.parse(line)); } catch (err) { call.reject(err); }
    });
    this.child.on('error', err => this.stop(err));
    this.child.on('close', code => this.stop(new Error('storage process closed: ' + code)));
  }
  stop(err) {
    this.closed = true;
    for (const call of this.pending.splice(0)) call.reject(err);
  }
  request(command) {
    if (this.closed) return Promise.reject(new Error('storage unavailable'));
    return new Promise((resolve, reject) => {
      this.pending.push({resolve, reject});
      this.child.stdin.write(JSON.stringify(command) + '\n');
    });
  }
  close() { this.child.stdin.end(); }
}

module.exports = {Worker};
