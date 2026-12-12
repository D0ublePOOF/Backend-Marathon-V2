const {audit} = require('./shiftIntake');
const {gate, update, monitor} = require('./supplyPacket');

const controls = new Map([
  ['priorityGate', gate],
  ['prioritySetGate', update],
  ['priorityLoad', monitor],
  ['priorityEvents', audit],
]);
module.exports = {controls};
