function step(previous, next, position, bias) {
  let start = 0, end = previous.length, after = next.length;
  while (start < end && start < after && previous[start] === next[start]) start++;
  while (end > start && after > start && previous[end - 1] === next[after - 1]) { end--; after--; }
  const deleted = position > start && position < end;
  let mapped = position;
  if (position > end) mapped += after - end;
  else if (start === end && position === start) mapped = bias === 'left' ? start : after;
  else if (position === end) mapped = after;
  else if (deleted) mapped = bias === 'left' ? start : after;
  return { start, end, after, mapped, deleted };
}
module.exports = { step };
