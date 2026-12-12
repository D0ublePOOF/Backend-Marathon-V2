CREATE INDEX IF NOT EXISTS release_layers ON layers(tenant,scope,release);
CREATE INDEX IF NOT EXISTS generation_actions ON plans(tenant,operation,generation);
