use crate::{bucket, cohort, wire};

pub struct Window {
    pub target: u64,
    pub salt: String,
    pub threshold: u32,
    pub subjects: Vec<String>,
}

pub fn parse(line: &str) -> Option<Window> {
    let mut parts = line.split('\t');
    if parts.next()? != "sample" { return None; }
    let target = parts.next()?.parse().ok()?;
    let salt = wire::unhex(parts.next()?)?;
    let threshold = parts.next()?.parse().ok()?;
    let subject_frame = parts.next()?;
    if subject_frame.is_empty() || threshold > 10_000 || parts.next().is_some() { return None; }
    let subjects: Option<Vec<_>> = subject_frame.split(',').map(wire::unhex).collect();
    let subjects = subjects?;
    if subjects.iter().any(String::is_empty) { return None; }
    Some(Window { target, salt, threshold, subjects })
}

pub fn windows(window: &Window) -> Vec<(u32, bool)> {
    window.subjects.iter().map(|subject| {
        let slot = bucket::locate(&window.salt, subject);
        (slot, cohort::includes(slot, window.threshold))
    }).collect()
}
