const { reserve } = require('../batch/admission');
const { deliver } = require('../batch/delivery');

function nextRun(job, budget) {
  const rows = [];
  let units = 0;
  for (const copy of job.copies.slice(job.delivered)) {
    if (units + copy.weight > budget) break;
    units += copy.weight;
    const last = rows.at(-1);
    if (last && last.service === copy.service) last.quantity++;
    else rows.push({...copy,quantity:1});
  }
  return {rows,units};
}

async function print(options, book, key, job, form, req) {
  const {channel, upstream, now, timeout, post} = options;
  const {rows,units} = nextRun(job,form.budget);
  const offset = job.delivered;
  const previous = job.state;
  job.state = 'running';
  try {
    const booking = await reserve(channel,key,now,rows);
    if (booking.decision === 'LIMIT') return [429,{error:'QUOTA',retryAfterMs:booking.waitMs}];
    if (booking.decision === 'OPEN') return [503,{error:'COOLDOWN'}];
    const lines = await deliver(channel,upstream,req,rows,booking,now,timeout,job.legacy);
    const codes = lines.flatMap(line => line.statuses);
    job.delivered += codes.length;
    job.billed += units;
    if (codes.some(status => status >= 400)) job.state = 'failed';
    else if (job.delivered === job.copies.length) job.state = 'done';
    else if (now() >= job.end) job.state = 'expired';
    else job.state = 'partial';
    post(job.desk,units,codes);
    const receipt = {sheet:form.sheet, job:job.ref, desk:job.desk, offset,
      count:codes.length, units, codes, state:job.state};
    book.runReceipts.set(form.sheet,{budget:form.budget,receipt});
    return [200,receipt];
  } finally {
    if (job.state === 'running') job.state = previous;
    book.refresh(now());
  }
}
module.exports = { print };
