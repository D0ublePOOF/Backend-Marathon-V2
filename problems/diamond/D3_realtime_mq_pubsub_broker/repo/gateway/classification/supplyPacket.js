const {instant} = require('../clock');
const {leaseScope, sequence} = require('./workerPacket');
const {limits} = require('./capacityLimits');

function gate(raw) { return {op:raw.op, ...leaseScope(raw)}; }
function update(raw) { return {...gate(raw), edition:sequence(raw.edition), limits:limits(raw.limits)}; }
function monitor(raw) { return {...gate(raw), now:instant(raw.now)}; }

module.exports = {gate, update, monitor};
