#[derive(Default)]
pub struct Circuit {
    pub failures: i64,
    epoch: u64,
    opened_at: Option<i64>,
    probes: i64,
    successes: i64,
}

impl Circuit {
    pub fn phase(&self, now: i64, cool: i64) -> &'static str {
        match self.opened_at {
            None => "CLOSED", Some(t) if now - t < cool => "OPEN", _ => "HALF_OPEN"
        }
    }
    pub fn admit(&mut self, now: i64, cool: i64, cap: i64) -> Option<u64> {
        match self.phase(now, cool) {
            "OPEN" => None,
            "HALF_OPEN" if self.probes >= cap => None,
            "HALF_OPEN" => { self.probes += 1; Some(self.epoch) }
            _ => Some(self.epoch)
        }
    }
    pub fn finish(&mut self, epoch: u64, status: i64, now: i64, trip: i64, recover: i64) {
        if epoch != self.epoch { return; }
        if self.opened_at.is_some() { self.probes = (self.probes - 1).max(0); }
        if status >= 500 {
            self.failures += 1;
            if self.opened_at.is_some() || self.failures >= trip {
                self.opened_at = Some(now); self.probes = 0; self.successes = 0; self.epoch += 1;
            }
        } else {
            self.failures = 0;
            if self.opened_at.is_some() {
                self.successes += 1;
                if self.successes >= recover {
                    self.opened_at = None; self.probes = 0; self.successes = 0; self.epoch += 1;
                }
            }
        }
    }
}
