mod circuit;
mod config;
mod engine;
mod window;
use std::io::{self, BufRead, Write};
use engine::Engine;

fn command(gateway: &mut Engine, line: &str) -> Option<String> {
    let fields: Vec<&str> = line.split_ascii_whitespace().collect();
    match fields.as_slice() {
        ["V"] => Some("WIRE 2".to_owned()),
        ["A" | "B", key, at, cost] => Some(gateway.admit(key, at.parse().ok()?, cost.parse().ok()?)),
        ["F", ticket, at, status] => Some(gateway.finish(ticket.parse().ok()?, at.parse().ok()?, status.parse().ok()?)),
        ["S", at] => Some(gateway.report(at.parse().ok()?)),
        _ => None,
    }
}

fn reply(gateway: &mut Engine, frame: &str) -> String {
    if let Some((id, payload)) = frame.split_once('|') {
        if id.is_empty() || !id.bytes().all(|b| b.is_ascii_digit()) { return "ERROR".to_owned(); }
        let result = command(gateway, payload).unwrap_or_else(|| "ERROR".to_owned());
        return format!("{id}|{result}");
    }
    command(gateway, frame).unwrap_or_else(|| "ERROR".to_owned())
}

fn main() {
    let mut gateway = Engine::new(config::Limits::from_args());
    let stdout = io::stdout();
    let mut out = stdout.lock();
    for line in io::stdin().lock().lines().map_while(Result::ok) {
        if writeln!(out, "{}", reply(&mut gateway, &line)).and_then(|_| out.flush()).is_err() { break; }
    }
}
