CREATE INDEX IF NOT EXISTS ix_legs_account ON legs(account, ref);
CREATE INDEX IF NOT EXISTS ix_payee ON vouchers(payee, kind);
CREATE INDEX IF NOT EXISTS ix_payer ON vouchers(payer, kind);
