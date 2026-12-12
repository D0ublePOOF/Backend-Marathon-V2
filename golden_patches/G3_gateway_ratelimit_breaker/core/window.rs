use std::collections::VecDeque;

#[derive(Default)]
pub struct Window {
    entries: VecDeque<(i64, i64)>,
    used: i128,
}

impl Window {
    pub fn available(&mut self, now: i64, span: i64, budget: i64, cost: i64) -> Result<i64, i64> {
        let cutoff = i128::from(now) - i128::from(span);
        while let Some(&(at, weight)) = self.entries.front() {
            if i128::from(at) > cutoff { break; }
            self.entries.pop_front();
            self.used -= i128::from(weight);
        }
        if cost <= 0 || cost > budget { return Err(span); }
        let capacity = i128::from(budget) - i128::from(cost);
        if self.used <= capacity { return Ok((capacity - self.used) as i64); }
        let mut remaining = self.used;
        for &(at, weight) in &self.entries {
            remaining -= i128::from(weight);
            if remaining <= capacity {
                let wait = i128::from(at) - cutoff;
                return Err(wait.clamp(1, i128::from(span)) as i64);
            }
        }
        Err(span)
    }

    pub fn spend(&mut self, now: i64, cost: i64) {
        self.entries.push_back((now, cost));
        self.used += i128::from(cost);
    }
}
