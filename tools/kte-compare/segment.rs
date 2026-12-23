//! Build as a temporary example in the pinned KTE checkout.
use std::{hint::black_box, time::Instant};

fn scan(texts: &[&str]) -> usize {
    texts.iter().map(|s| kte_unicode::clusters(s).count()).sum()
}

fn main() {
    let corpus: serde_json::Value =
        serde_json::from_str(include_str!("../../../tests/corpus/khmer_corpus.json")).unwrap();
    let texts: Vec<&str> = corpus
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["text"].as_str().unwrap())
        .collect();
    println!("{} inputs, {} clusters", texts.len(), scan(&texts));
    for batch in 0..=10 {
        let start = Instant::now();
        for _ in 0..10000 {
            black_box(scan(black_box(&texts)));
        }
        if batch != 0 {
            println!("{} ns/corpus", start.elapsed().as_nanos() / 10000);
        }
    }
}
