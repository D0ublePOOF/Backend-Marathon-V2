use crate::wire;
use std::fmt::Write;

#[derive(Clone, Copy)]
struct Interval {
    epoch: u64,
    started: u64,
    deadline: u64,
}

fn framed_hash(fields: &[&[u8]]) -> u64 {
    let mut state = 0xcbf29ce484222325u64;
    for field in fields {
        let size = (field.len() as u32).to_be_bytes();
        for &byte in size.iter().chain(field.iter()) {
            state = (state ^ u64::from(byte)).wrapping_mul(0x100000001b3u64);
        }
    }
    state
}

impl Interval {
    fn parse(fields: &mut std::str::Split<'_, char>) -> Option<Self> {
        let interval = Self {
            epoch: fields.next()?.parse().ok()?,
            started: fields.next()?.parse().ok()?,
            deadline: fields.next()?.parse().ok()?,
        };
        if fields.next().is_some() || interval.epoch == 0 || interval.started >= interval.deadline {
            return None;
        }
        Some(interval)
    }
}

pub fn read(line: &str) -> Option<String> {
    let mut fields = line.split('\t');
    if fields.next()? != "lease" { return None; }
    let tenant = wire::unhex(fields.next()?)?;
    let request = wire::unhex(fields.next()?)?;
    let stamp = wire::unhex(fields.next()?)?;
    let owner = wire::unhex(fields.next()?)?;
    let interval = Interval::parse(&mut fields)?;
    let state = framed_hash(&[b"schedule-lease-v1", tenant.as_bytes(), request.as_bytes(),
                              stamp.as_bytes(), owner.as_bytes(), &interval.epoch.to_be_bytes(),
                              &interval.started.to_be_bytes(), &interval.deadline.to_be_bytes()]);
    let mut output = String::from("OK");
    write!(output, "\t{state:016x}").ok()?;
    Some(output)
}
