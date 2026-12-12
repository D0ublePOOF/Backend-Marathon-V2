SELECT checkpoints.request, checkpoints.target, checkpoints.witness,
       handovers.generation AS applied_generation
  FROM checkpoints
  LEFT JOIN handovers USING (tenant, request)
 WHERE checkpoints.tenant = ?
 ORDER BY checkpoints.request COLLATE BINARY
