pub fn unhex(text: &str) -> Option<String> {
    if text.len() % 2 != 0 || !text.is_ascii() { return None; }
    let raw: Option<Vec<u8>> = (0..text.len()).step_by(2)
        .map(|i| u8::from_str_radix(&text[i..i + 2], 16).ok()).collect();
    String::from_utf8(raw?).ok()
}

pub fn parse(line: &str) -> Option<(String, String, u32)> {
    let mut p = line.split('\t');
    if p.next()? != "bucket" { return None; }
    let salt = unhex(p.next()?)?;
    let subject = unhex(p.next()?)?;
    let threshold: u32 = p.next()?.parse().ok()?;
    if p.next().is_some() || threshold > 10_000 { return None; }
    Some((salt, subject, threshold))
}
