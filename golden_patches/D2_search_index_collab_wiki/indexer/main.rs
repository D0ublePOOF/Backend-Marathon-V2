mod tokens;
mod recovery;
mod wire;
use std::io::{self, Read};

fn main() {
    let mut body = String::new();
    io::stdin().read_to_string(&mut body).expect("UTF-8 source");
    let mut args = std::env::args().skip(1);
    if args.next().as_deref() == Some("--recovery") {
        let rev = args.next().expect("edition");
        let dialect = args.next().expect("dialect");
        recovery::emit(&body, &rev, &dialect).expect("concordance frame");
        return;
    }
    for term in tokens::terms(&body) {
        println!("{}\t{}\t{}", wire::hex(term.word.as_bytes()), term.start, term.end);
    }
}
