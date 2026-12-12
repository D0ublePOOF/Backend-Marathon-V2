use crate::{sample_digest, sample_wire};
use std::fmt::Write;

pub fn read(line: &str) -> Option<String> {
    let window = sample_wire::parse(line)?;
    let outcomes = sample_wire::windows(&window);
    let mut output = format!("OK\t{}", sample_digest::digest(&window, &outcomes));
    for (bucket, branch) in outcomes {
        write!(output, "\t{}:{}", bucket, u8::from(branch)).ok()?;
    }
    Some(output)
}
