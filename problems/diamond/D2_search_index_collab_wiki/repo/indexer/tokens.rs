pub struct Term { pub word: String, pub start: usize, pub end: usize }

pub fn terms(text: &str) -> Vec<Term> {
    let mut result = Vec::new();
    let mut first = None;
    for (i, c) in text.char_indices().chain(std::iter::once((text.len(), ' '))) {
        if c.is_alphanumeric() {
            first.get_or_insert(i);
        } else if let Some(s) = first.take() {
            let term = &text[s..i];
            result.push(Term { word: term.to_ascii_lowercase(),
                start: text[..s].chars().count(), end: text[..i].chars().count() });
        }
    }
    result
}
