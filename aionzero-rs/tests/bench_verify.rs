//! Microbenchmark de `intake::verify`. NO se ejecuta con `cargo test` normal.
//!
//!     cargo test --release --test bench_verify -- --ignored --nocapture
//!
//! Imprime una línea por carga, `BENCH<TAB>carga<TAB>bytes<TAB>mediana_us`,
//! para que `benchmarks/ai_code_verification/bench.py --rust` las recoja y las
//! ponga al lado de las de Python (mismas cargas, misma máquina).

use std::time::Instant;
use aionzero_rs::intake::verify;

fn median_us(mut samples: Vec<f64>) -> f64 {
    samples.sort_by(|a, b| a.partial_cmp(b).unwrap());
    samples[samples.len() / 2]
}

fn prose(n: usize) -> String {
    const LINE: &str = "La capa no finge entender texto libre. Cada artefacto recibe un hash. ";
    LINE.repeat(n / LINE.len() + 1)[..n].to_string()
}

fn python_source(n: usize) -> String {
    const LINE: &str = "def f(x):\n    return x + 1  # comentario\n\n";
    LINE.repeat(n / LINE.len() + 1)[..n].to_string()
}

fn json_doc(n: usize) -> String {
    const ITEM: &str = "{\"id\": 12345, \"name\": \"elementoñ\", \"score\": 0.815, \
                        \"tags\": [\"a\", \"b\"], \"ok\": true, \"meta\": null},";
    let mut s = String::from("{\"items\": [");
    while s.len() < n {
        s.push_str(ITEM);
    }
    s.push_str("{}]}");
    s
}

fn bench(name: &str, text: &str) {
    // Al menos 20 iteraciones y ~0,2 s de medición por carga.
    for _ in 0..5 {
        std::hint::black_box(verify(std::hint::black_box(&text)));
    }
    let t = Instant::now();
    verify(std::hint::black_box(&text));
    let one = t.elapsed().as_secs_f64().max(1e-9);
    let iters = ((0.2 / one) as usize).clamp(20, 200_000);
    let mut samples = Vec::with_capacity(iters);
    for _ in 0..iters {
        let t = Instant::now();
        std::hint::black_box(verify(std::hint::black_box(&text)));
        samples.push(t.elapsed().as_secs_f64() * 1e6);
    }
    let status = match verify(&text).status {
        aionzero_rs::intake::Status::Verified => "verified",
        aionzero_rs::intake::Status::Rejected => "rejected",
        aionzero_rs::intake::Status::Unsupported => "unsupported",
    };
    // El estado va en la línea: «unsupported» significa que el puerto NO verificó
    // (no hay hash) y su tiempo no es comparable con el de Python.
    eprintln!("BENCH\t{}\t{}\t{:.3}\t{}", name, text.len(), median_us(samples), status);
}

#[test]
#[ignore = "microbenchmark: ejecutar con --ignored --nocapture"]
fn bench_verify() {
    bench("prose_39B", "una frase corta de prosa sin estructura");
    bench("json_35B", r#"{"key": "value", "n": 42, "f": 1.5}"#);
    bench("prose_2KB", &prose(2_000));
    bench("prose_20KB", &prose(20_000));
    bench("prose_100KB", &prose(100_000));
    bench("prose_1MB", &prose(1_000_000));
    bench("python_100KB", &python_source(100_000));
    bench("json_100KB", &json_doc(100_000));
    bench("json_1MB", &json_doc(1_000_000));
}
