use std::collections::VecDeque;

#[derive(Default)]
pub struct Window(VecDeque<(i64, i64)>);

impl Window {
    pub fn available(&mut self, now: i64, span: i64, budget: i64, cost: i64) -> Result<i64, i64> {
        while self.0.front().is_some_and(|e| e.0 <= now - span) { self.0.pop_front(); }
        let used = self.0.len() as i64;
        if used + cost > budget {
            let mut freed = 0;
            for &(at, weight) in &self.0 {
                freed += weight;
                if used - freed + cost <= budget { return Err(at + span - now); }
            }
            return Err(span);
        }
        Ok(budget - used - cost)
    }
    pub fn spend(&mut self, now: i64, cost: i64) { self.0.push_back((now, cost)); }
}
