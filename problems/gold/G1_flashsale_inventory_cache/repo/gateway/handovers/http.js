async function post(pool, action, payload, res) {
  const result = await pool.execute(action, payload);
  if (result.body.state === 'ready' && action === 'stage_handover') res.set('Cache-Control', 'no-store');
  return res.status(result.status).json(result.body);
}

function parseCounter(read) {
  try { return read(); }
  catch (error) { throw Object.assign(new Error(error.message), { status: 422 }); }
}

module.exports = { post, parseCounter };
