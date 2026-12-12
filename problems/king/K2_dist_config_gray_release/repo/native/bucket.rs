const OFFSET: u32 = 2_166_136_261;
const PRIME: u32 = 16_777_619;

pub fn locate(salt: &str, subject: &str) -> u32 {
    let mut state = OFFSET;
    for field in [salt, subject] {
        let width = field.chars().count() as u32;
        for byte in width.to_be_bytes().iter().chain(field.as_bytes().iter()) {
            state = (state ^ *byte as u32).wrapping_mul(PRIME);
        }
    }
    state % 10_000
}
