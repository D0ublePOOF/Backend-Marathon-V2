'use strict';

function errorReply() {
  return { status: 502, body: { error: 'UPSTREAM_ERROR' } };
}

async function dispatch(upstream, context, req, timeoutMs) {
  const controller = new AbortController();
  let timer;
  try {
    const deadline = new Promise(resolve => {
      timer = setTimeout(() => {
        resolve(errorReply());
        controller.abort();
      }, timeoutMs);
    });
    const delivery = Promise.resolve().then(() => upstream(context.route, req, {
      signal: controller.signal,
      station: context.station,
    }));
    const reply = await Promise.race([deadline, delivery]);
    if (!Number.isInteger(reply?.status) || reply.status < 200 || reply.status > 599) return errorReply();
    return reply;
  } catch {
    return errorReply();
  } finally {
    clearTimeout(timer);
  }
}

module.exports = { dispatch };
