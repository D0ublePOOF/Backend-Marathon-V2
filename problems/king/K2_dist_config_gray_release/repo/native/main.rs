mod bucket;
mod cohort;
mod seal;
mod wire;
mod sample_wire;
mod sample_digest;
mod sample_results;
mod impact_wire;
mod impact_results;
mod lease;

use std::io::{self, BufRead, Write};
fn main() {
    let input = io::stdin();
    let mut out = io::BufWriter::new(io::stdout().lock());
    for line in input.lock().lines() {
        let Ok(line) = line else { break };
        let response = match wire::parse(&line) {
            Some((salt, subject, threshold)) => {
                let n = bucket::locate(&salt, &subject);
                format!("OK\t{}\t{}", n, if cohort::includes(n, threshold) {"candidate"} else {"stable"})
            }
            None => match line.strip_prefix("seal\t").and_then(wire::unhex) {
                Some(data) => format!("OK\t{}", seal::witness(&data)),
                None => sample_results::read(&line).or_else(|| impact_results::read(&line)).or_else(|| lease::read(&line)).unwrap_or_else(|| "ERR\tframe".into()),
            },
        };
        if writeln!(&mut out, "{}", response).and_then(|_| out.flush()).is_err() { break }
    }
}
