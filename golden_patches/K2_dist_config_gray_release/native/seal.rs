const INITIAL: u64 = 0xcbf29ce484222325;
const PRIME: u64 = 0x100000001b3;

pub fn witness(data: &str) -> String {
    let mut value = INITIAL;
    for &byte in data.as_bytes() {
        value = (value ^ u64::from(byte)).wrapping_mul(PRIME);
    }
    format!("{:016x}", value)
}
