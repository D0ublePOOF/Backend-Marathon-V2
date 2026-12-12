use crate::impact_wire::{apply, parse};
use std::fmt::Write;

pub fn read(line: &str) -> Option<String> {
    let request = parse(line)?;
    let mut reply = String::with_capacity(2 + request.topics.len() * 15);
    reply.push_str("OK");
    for label in &request.topics {
        let (before, in_before) = apply(&request.left, request.left_limit, label);
        let (after, in_after) = apply(&request.right, request.right_limit, label);
        write!(reply, "\t{before}:{}:{after}:{}", u8::from(in_before), u8::from(in_after)).ok()?;
    }
    Some(reply)
}
