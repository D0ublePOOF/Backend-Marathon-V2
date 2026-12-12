use crate::impact_wire::{apply, parse};
use std::fmt::Write;

pub fn read(line: &str) -> Option<String> {
    let request = parse(line)?;
    let mut reply = String::from("OK");
    for label in request.topics {
        let (a, x) = apply(&request.left, request.left_limit, &label);
        let (b, y) = apply(&request.left, request.right_limit, &label);
        write!(reply, "\t{a}:{}:{b}:{}", u8::from(x), u8::from(y)).ok()?;
    }
    Some(reply)
}
