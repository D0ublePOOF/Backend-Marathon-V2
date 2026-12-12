use crate::{seal, wire};

pub fn read(line: &str) -> Option<String> {
    let mut fields = line.split('\t');
    if fields.next()? != "lease" { return None; }
    let _tenant = wire::unhex(fields.next()?)?;
    let request = wire::unhex(fields.next()?)?;
    let stamp = fields.next()?;
    let epoch: u64 = fields.next()?.parse().ok()?;
    let owner = wire::unhex(fields.next()?)?;
    let _deadline: u64 = fields.next()?.parse().ok()?;
    if fields.next().is_some() { return None; }
    Some(format!("OK\t{}", seal::witness(&format!("{request}:{stamp}:{owner}:{epoch}"))))
}
