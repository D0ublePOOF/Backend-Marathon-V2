SELECT checkpoints.request, checkpoints.target, checkpoints.witness,
       changes.generation AS applied_generation
  FROM checkpoints
  LEFT JOIN changes
    ON changes.tenant = checkpoints.tenant
   AND changes.request = 'reconcile:' || checkpoints.request
 WHERE checkpoints.tenant = ?
 ORDER BY checkpoints.request COLLATE BINARY
