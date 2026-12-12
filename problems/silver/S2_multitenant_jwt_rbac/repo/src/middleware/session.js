const jwt = require('jsonwebtoken');

function session(config) {
  return (req, res, next) => {
    try {
      const [scheme, ticket] = (req.get('Authorization') || '').split(' ');
      if (scheme !== 'Bearer' || !ticket) throw new Error('session');
      const claims = jwt.verify(ticket, config.key, { algorithms: ['HS256'], issuer: 'staff-directory', audience: 'desk' });
      if (typeof claims.sub !== 'string' || typeof claims.tenant !== 'string') throw new Error('session');
      req.actor = { user: claims.sub, tenant: claims.tenant };
      next();
    } catch {
      res.status(401).json({ error: 'session_required' });
    }
  };
}
module.exports = { session };
