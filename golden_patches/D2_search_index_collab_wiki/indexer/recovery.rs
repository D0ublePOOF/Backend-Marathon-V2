use std::io::{self, Write};
use crate::{tokens::terms, wire::hex};

#[derive(Clone, Copy)]
enum Dialect {
    Scalar,
    Byte,
}

impl Dialect {
    fn parse(label: &str) -> io::Result<Self> {
        match label {
            "scalar" => Ok(Self::Scalar),
            "byte" => Ok(Self::Byte),
            _ => Err(io::Error::new(io::ErrorKind::InvalidInput, "unknown concordance dialect")),
        }
    }
}

pub fn emit(body: &str, revision: &str, label: &str) -> io::Result<()> {
    let dialect = Dialect::parse(label)?;
    let revision: u64 = revision.parse().map_err(|_| {
        io::Error::new(io::ErrorKind::InvalidInput, "invalid edition number")
    })?;
    let words = terms(body);
    let mut output = io::BufWriter::new(io::stdout().lock());
    writeln!(output, "folio\t{revision}\t{label}\t{}\t{}", body.len(), words.len())?;
    let mut chars = body.char_indices().chain(std::iter::once((body.len(), '\0'))).enumerate().peekable();
    for term in words {
        let (start, end) = match dialect {
            Dialect::Byte => (term.start, term.end),
            Dialect::Scalar => {
                while chars.peek().is_some_and(|(_, (byte, _))| *byte < term.start) {
                    chars.next();
                }
                let start = chars.peek().ok_or(io::ErrorKind::InvalidData)?.0;
                while chars.peek().is_some_and(|(_, (byte, _))| *byte < term.end) {
                    chars.next();
                }
                let end = chars.peek().ok_or(io::ErrorKind::InvalidData)?.0;
                (start, end)
            }
        };
        writeln!(output, "{}\t{start}\t{end}", hex(term.word.as_bytes()))?;
    }
    output.flush()
}
