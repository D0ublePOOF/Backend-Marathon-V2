pub struct Limits {
    pub budget: i64, pub span: i64, pub failures: i64, pub cool: i64,
    pub probes: i64, pub recover: i64,
}

impl Limits {
    pub fn from_args() -> Self {
        let n: Vec<i64> = std::env::args().skip(1).map(|s| s.parse().expect("integer setting")).collect();
        assert!(n.len() == 6 && n.iter().all(|&v| v > 0));
        Self { budget: n[0], span: n[1], failures: n[2], cool: n[3], probes: n[4], recover: n[5] }
    }
}
