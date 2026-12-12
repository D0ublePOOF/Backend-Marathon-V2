use std::collections::HashMap;
use super::{circuit::Circuit, config::Limits, window::Window};

pub struct Engine {
    config: Limits,
    circuit: Circuit,
    windows: HashMap<String, Window>,
    receipts: HashMap<u64, u64>,
    sequence: u64,
}
impl Engine {
    pub fn new(config: Limits) -> Self {
        Self { config, circuit: Circuit::default(), windows: HashMap::new(), receipts: HashMap::new(), sequence: 0 }
    }
    pub fn admit(&mut self, key: &str, now: i64, cost: i64) -> String {
        let limit = &self.config;
        let window = self.windows.entry(key.to_owned()).or_default();
        match window.available(now, limit.span, limit.budget, cost) {
            Err(wait) => format!("LIMIT 0 {}", wait),
            Ok(left) => {
                if let Some(epoch) = self.circuit.admit(now, limit.cool, limit.probes) {
                    self.sequence += 1;
                    self.receipts.insert(self.sequence, epoch);
                    window.spend(now, cost);
                    format!("SEND {} {}", left, self.sequence)
                } else { "OPEN 0 0".to_owned() }
            }
        }
    }
    pub fn finish(&mut self, ticket: u64, now: i64, status: i64) -> String {
        if let Some(epoch) = self.receipts.remove(&ticket) {
            self.circuit.finish(epoch, status, now, self.config.failures, self.config.recover);
        }
        "OK".to_owned()
    }
    pub fn report(&self, now: i64) -> String {
        format!("{} {}", self.circuit.phase(now, self.config.cool), self.circuit.failures)
    }
}
