use crate::sample_wire::Window;

const OFFSET: u64 = 0xcbf29ce484222325;
const PRIME: u64 = 0x100000001b3;

fn append(value: &mut u64, input: &[u8]) {
    let count = (input.len() as u32).to_be_bytes();
    for byte in count.iter().chain(input) {
        *value = (*value ^ u64::from(*byte)).wrapping_mul(PRIME);
    }
}

pub fn digest(window: &Window, buckets: &[(u32, bool)]) -> String {
    let mut value = OFFSET;
    append(&mut value, b"roster-v1");
    append(&mut value, &window.target.to_be_bytes());
    append(&mut value, window.salt.as_bytes());
    append(&mut value, &window.threshold.to_be_bytes());
    append(&mut value, &(buckets.len() as u32).to_be_bytes());
    for (subject, &(bucket, included)) in window.subjects.iter().zip(buckets) {
        append(&mut value, subject.as_bytes());
        append(&mut value, &bucket.to_be_bytes());
        append(&mut value, &[u8::from(included)]);
    }
    format!("{value:016x}")
}
