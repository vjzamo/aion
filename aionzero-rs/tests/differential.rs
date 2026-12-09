//! Verificación diferencial cross-impl (changelog XV, R3/R4/R5).
//!
//! Verdad terreno: `tests/goldens.json` — generado DESDE la implementación
//! Python CONGELADA (`aionzero.ops.validate_op`, `aionzero.store._build_cum`)
//! con `tools/gen_goldens.py`. Este test exige byte-identidad del puerto
//! Rust contra esos goldens: cualquier divergencia de mensaje/semántica
//! falla aquí antes de que el puerto se use para algo.

use aionzero_rs::cum::build_cum;
use aionzero_rs::json::{parse, Value};
use aionzero_rs::ops::validate_op;

fn goldens() -> Value {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/goldens.json");
    let txt = std::fs::read_to_string(path)
        .expect("tests/goldens.json — regenerar con tools/gen_goldens.py");
    parse(&txt).expect("goldens.json debe ser JSON válido")
}

fn as_arr<'a>(v: &'a Value, what: &str) -> &'a [Value] {
    match v {
        Value::Arr(a) => a,
        _ => panic!("golden '{}': se esperaba array", what),
    }
}

/// R3: identidad de validación de ops (batería golden completa).
#[test]
fn r3_validacion_ops_identica() {
    let g = goldens();
    let cases = as_arr(g.get("ops").expect("clave ops"), "ops");
    assert!(cases.len() >= 18, "batería golden insuficiente: {}", cases.len());
    let mut n_valid = 0usize;
    let mut n_invalid = 0usize;
    for (idx, case) in cases.iter().enumerate() {
        let input = case.get("input").unwrap().clone();
        let expected = match case.get("expected").unwrap() {
            Value::Null => None,
            Value::Str(s) => Some(s.clone()),
            other => panic!("golden[{}]: expected inválido: {:?}", idx, other),
        };
        let actual = validate_op(&input);
        assert_eq!(actual.as_deref(), expected.as_deref(),
                   "golden[{}] input={:?} — divergencia Rust vs Python congelado",
                   idx, input);
        if expected.is_none() { n_valid += 1 } else { n_invalid += 1 }
    }
    // la batería cubre ambas ramas (sino, el golden está mal generado)
    assert!(n_valid > 0 && n_invalid > 0,
            "batería debe cubrir válidas e inválidas ({} / {})", n_valid, n_invalid);
}

/// R4: identidad de la construcción del cumulativo.
#[test]
fn r4_cumulativo_identico() {
    let g = goldens();
    let cases = as_arr(g.get("cum").expect("clave cum"), "cum");
    assert!(cases.len() >= 4, "batería golden insuficiente: {}", cases.len());
    for (idx, case) in cases.iter().enumerate() {
        let units: Vec<String> = as_arr(case.get("units").unwrap(), "units")
            .iter()
            .map(|v| match v {
                Value::Str(s) => s.clone(),
                other => panic!("golden cum[{}]: unit no-string: {:?}", idx, other),
            })
            .collect();
        let expected = match case.get("expected").unwrap() {
            Value::Str(s) => s.clone(),
            other => panic!("golden cum[{}]: expected no-string: {:?}", idx, other),
        };
        let actual = build_cum(&units);
        assert_eq!(actual, expected,
                   "golden cum[{}] — divergencia build_cum vs Python congelado", idx);
    }
}

/// R5: determinismo (mismo input → mismo output en corridas sucesivas).
#[test]
fn r5_determinismo() {
    let g = goldens();
    for case in as_arr(g.get("ops").expect("ops"), "ops") {
        let input = case.get("input").unwrap().clone();
        assert_eq!(validate_op(&input), validate_op(&input));
    }
    for case in as_arr(g.get("cum").expect("cum"), "cum") {
        let units: Vec<String> = as_arr(case.get("units").unwrap(), "units")
            .iter()
            .map(|v| match v { Value::Str(s) => s.clone(), _ => unreachable!() })
            .collect();
        assert_eq!(build_cum(&units), build_cum(&units));
    }
}

/// R2 (complemento sobre corpus): el parser de goldens parsea el corpus
/// completo de ops con la estructura de tipos correcta.
#[test]
fn r2_parser_corpus_completo() {
    let g = goldens(); // el goldens.json entero pasa por el parser estricto
    assert!(g.get("ops").is_some() && g.get("cum").is_some());
    for case in as_arr(g.get("ops").expect("ops"), "ops") {
        // el corpus cubre objetos (casos normales) y no-objetos (rama
        // "op debe ser un objeto JSON"): cualquier Value es aceptable
        assert!(case.get("input").is_some());
        assert!(case.get("expected").is_some());
    }
}