const {text} = require('../validation');
const {instant} = require('../clock');
const {segments} = require('../routing/topics');
const {payload} = require('../payload');
const {color} = require('./priority');
const {convert} = require('./dispatchTape');

function publication(raw) {
  const input = raw.op === 'priorityTape' ? convert(raw) : raw;
  return { op:'publish', lane:text(input.lane), key:text(input.key), topic:segments(input.topic, false),
    wire:payload(input.body), color:color(input.color), release:instant(input.release) };
}

module.exports = {publication};
