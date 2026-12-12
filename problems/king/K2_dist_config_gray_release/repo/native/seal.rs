const INITIAL: u64 = 0xcbf29ce484222325;
const PRIME: u64 = 0x100000001b3;

pub fn witness(data: &str) -> String {
    let mut value = INITIAL;
    for unit in data.encode_utf16() {
        value = (value ^ u64::from(unit)).wrapping_mul(PRIME);
    }
    format!("{:016x}", value)
}
