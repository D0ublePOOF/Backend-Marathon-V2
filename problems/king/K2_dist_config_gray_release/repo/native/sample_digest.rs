use crate::{sample_wire::Window, seal};

pub fn digest(window: &Window, _buckets: &[(u32, bool)]) -> String {
    seal::witness(&format!("{}:{}", window.target, window.salt))
}
