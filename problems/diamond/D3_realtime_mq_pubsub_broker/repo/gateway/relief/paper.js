const { InputError } = require('../validation');
const operations = new Set([
  'legacyBoardTape','boardDrill','boardCandidates','boardRoster','boardTape','boardPlan','boardRead','boardState',
  'boardStep','boardSeal','boardLog','legacyBoardStep',
]);

const format = require('./forms/yard-strip-v1.json');
const max = BigInt(Number.MAX_SAFE_INTEGER);

function unsigned(raw) {
  if (typeof raw !== 'string' || !/^[0-9]+$/u.test(raw)) throw new InputError();
  const value = BigInt(raw);
  if (value > max) throw new InputError();
  return value;
}

function relative(raw,clock) {
  if (raw === format.empty) return null;
  if (typeof raw !== 'string' || !/^[+-][0-9]+$/u.test(raw)) throw new InputError();
  const value = clock + BigInt(raw);
  if (value < 0n || value > max) throw new InputError();
  return Number(value);
}

function directory(operators) {
  if (!Array.isArray(operators)) throw new InputError();
  const seen = new Set();
  for (const operator of operators) {
    if (typeof operator !== 'string' || !operator.isWellFormed() ||
        !operator.length || Array.from(operator).length > 80 || seen.has(operator)) throw new InputError();
    seen.add(operator);
  }
  return operators;
}

function readStrip(raw) {
  if (raw.edition !== format.edition || !Array.isArray(raw.cards)) throw new InputError();
  const clock = unsigned(raw.at), tail = unsigned(raw.tail);
  const workers = directory(raw.operators);
  let cursor = unsigned(raw.base);
  const rows = raw.cards.map(card => {
    if (!Array.isArray(card) || card.length !== format.columns.length) throw new InputError();
    const data = Object.fromEntries(format.columns.map((name,index) => [name,card[index]]));
    const jump = unsigned(data.jump), index = unsigned(data.operator);
    if (!jump || cursor + jump > max || index > BigInt(workers.length)) throw new InputError();
    if (!Object.hasOwn(format.states,data.mark)) throw new InputError();
    cursor += jump;
    return {
      seq:Number(cursor),key:data.ticket,state:format.states[data.mark],
      attempt:Number(unsigned(data.try)),generation:Number(unsigned(data.wave)),
      owner:index === 0n ? null : workers[Number(index)-1],
      until:relative(data.lease,clock),due:relative(data.wake,clock),
    };
  });
  if (tail !== cursor) throw new InputError();
  return {op:'boardTape',lane:raw.channel,group:raw.station,tape:raw.roll,now:Number(clock),rows};
}

function businessNumber(raw) {
  return Number(unsigned(raw));
}

function decodeLine(row) {
  if (!row || typeof row !== 'object') throw new InputError();
  const marks = {IN:'take',OUT:'release'};
  if (!Object.hasOwn(marks,row.mark)) throw new InputError();
  return {shard:row.partition,member:row.desk,op:marks[row.mark]};
}

function packet(raw) {
  if (raw.op === 'legacyBoardTape') return readStrip(raw);
  if (raw.op !== 'legacyBoardStep') return raw;
  if (!Array.isArray(raw.items)) throw new InputError();
  return {
    op:'boardStep',lane:raw.channel,group:raw.station,plan:raw.sheet,ticket:raw.bill,
    base:businessNumber(raw.serial),now:businessNumber(raw.tick),actions:raw.items.map(decodeLine),
  };
}
module.exports = {operations,packet};
