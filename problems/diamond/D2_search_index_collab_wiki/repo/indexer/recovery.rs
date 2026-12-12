use crate::{tokens, wire};

pub fn emit(body: &str, revision: &str, dialect: &str) {
    let words = tokens::terms(body);
    println!("folio\t{revision}\t{dialect}\t{}\t{}", body.len(), words.len());
    for term in words {
        println!("{}\t{}\t{}", wire::hex(term.word.as_bytes()), term.start, term.end);
    }
}
