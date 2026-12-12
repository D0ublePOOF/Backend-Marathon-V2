use crate::{bucket, cohort, wire};

pub struct Comparison {
    pub left: String,
    pub right: String,
    pub left_limit: u32,
    pub right_limit: u32,
    pub topics: Vec<String>,
}

pub fn parse(line: &str) -> Option<Comparison> {
    let fields: Vec<_> = line.split('\t').collect();
    let ["impact", a, x, b, y, users] = fields.as_slice() else { return None; };
    let left_limit = x.parse().ok()?;
    let right_limit = y.parse().ok()?;
    if left_limit > 10000 || right_limit > 10000 { return None; }
    let topics: Option<Vec<String>> = users.split(',').map(wire::unhex).collect();
    let topics = topics?;
    if topics.len() > 48 || topics.iter().any(String::is_empty) { return None; }
    Some(Comparison { left: wire::unhex(a)?, right: wire::unhex(b)?, left_limit, right_limit, topics })
}

pub fn apply(seed: &str, weight: u32, label: &str) -> (u32, bool) {
    let slot = bucket::locate(seed, label);
    (slot, cohort::includes(slot, weight))
}
