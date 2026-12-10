//! Verificación diferencial de intake: el puerto Rust contra goldens generados
//! DESDE la implementación Python (revisión de paridad XLIII).
//!
//! Regenerar los goldens (nunca editarlos a mano):
//!
//!     python3 aionzero-rs/tools/gen_intake_goldens.py \
//!         > aionzero-rs/tests/goldens_intake.json
//!
//! Tres comprobaciones independientes:
//! - `intake_verify_matches_python_goldens`: clase, estado, hash y código de
//!   error de `verify` + `canonicalize` sobre el corpus (`mode` por caso).
//! - `float_canonical_form_matches_python_repr`: fuzz de flotantes.
//! - `json_canonical_form_matches_python_dumps`: fuzz de parseo + canonicalización.

use aionzero_rs::canon_json::canon_json;
use aionzero_rs::intake::{canonicalize, verify, Status, ERR_BIGINT};
use aionzero_rs::json::{parse, parse_json, Value};

fn goldens() -> Value {
    let path = concat!(env!("CARGO_MANIFEST_DIR"), "/tests/goldens_intake.json");
    let txt = std::fs::read_to_string(path)
        .expect("tests/goldens_intake.json — regenerar con tools/gen_intake_goldens.py");
    parse(&txt).expect("goldens_intake.json debe ser JSON estricto válido")
}

fn arr<'a>(v: &'a Value, key: &str) -> &'a [Value] {
    match v.get(key) {
        Some(Value::Arr(a)) => a,
        _ => panic!("golden: falta el array '{}'", key),
    }
}

fn text<'a>(v: &'a Value, key: &str) -> &'a str {
    match v.get(key) {
        Some(Value::Str(s)) => s,
        _ => panic!("golden: falta la cadena '{}'", key),
    }
}

fn opt_text<'a>(v: &'a Value, key: &str) -> Option<&'a str> {
    match v.get(key) {
        Some(Value::Str(s)) => Some(s),
        Some(Value::Null) | None => None,
        _ => panic!("golden: '{}' inesperado", key),
    }
}

/// Clase esperada como texto; `null` de Python (guardas) es «none».
fn class_text<'a>(exp: &'a Value) -> &'a str {
    exp.get("class").and_then(|c| match c {
        Value::Str(s) => Some(s.as_str()),
        _ => None,
    }).unwrap_or("none")
}

fn is_true(v: &Value, key: &str) -> bool {
    matches!(v.get(key), Some(Value::Bool(true)))
}

fn status_name(status: Status) -> &'static str {
    match status {
        Status::Verified => "verified",
        Status::Rejected => "rejected",
        Status::Unsupported => "unsupported",
    }
}

fn check_canon(exp: &Value, got: &aionzero_rs::intake::Canonical, id: &str, fails: &mut Vec<String>) {
    let mut bad = Vec::new();
    if class_text(exp) != got.class.as_str() {
        bad.push(format!("class {}≠{}", got.class.as_str(), class_text(exp)));
    }
    if exp.get("class").is_none() && got.class.as_str() != "none" {
        bad.push(format!("class {}≠none", got.class.as_str()));
    }
    if text(exp, "status") != status_name(got.status) {
        bad.push(format!("status {}≠{}", status_name(got.status), text(exp, "status")));
    }
    if got.canonical.as_deref() != opt_text(exp, "canonical") {
        bad.push(format!("canonical {:?}≠{:?}", got.canonical, opt_text(exp, "canonical")));
    }
    if got.hash.as_deref() != opt_text(exp, "hash") {
        bad.push(format!("hash {:?}≠{:?}", got.hash, opt_text(exp, "hash")));
    }
    let got_code = got.error.as_ref().map(|e| e.code.as_str());
    if got_code != opt_text(exp, "error") {
        bad.push(format!("error {:?}≠{:?}", got_code, opt_text(exp, "error")));
    }
    match (exp.get("blocks"), got.blocks.as_ref()) {
        (Some(Value::Arr(exp_blocks)), Some(got_blocks)) if exp_blocks.len() == got_blocks.len() => {
            for (i, (e, g)) in exp_blocks.iter().zip(got_blocks.iter()).enumerate() {
                check_canon(e, g, &format!("{id}#block{i}"), fails);
            }
        }
        (Some(_), _) => bad.push(format!("blocks: esperados, obtenidos {}", got.blocks.is_some())),
        _ => {}
    }
    if !bad.is_empty() {
        fails.push(format!("canonicalize {id}: {}", bad.join(" · ")));
    }
}

#[test]
fn intake_verify_matches_python_goldens() {
    let g = goldens();
    let cases = arr(&g, "cases");
    let meta = g.get("meta").expect("meta");
    let mut fails = Vec::new();
    let (mut full, mut class_only, mut gaps) = (0usize, 0usize, 0usize);

    for case in cases {
        let id = text(case, "id");
        let input = text(case, "text");
        let exp = case.get("expect").expect("expect");
        let v = verify(input);
        let got_class = v.class.as_str();
        let got_status = status_name(v.status);
        let got_code = v.error.as_ref().map(|e| e.code.as_str());
        let summary = format!(
            "esperado class={} ok={} hash={} code={:?} · obtenido class={} status={} hash={} code={:?}",
            class_text(exp), is_true(exp, "ok"), opt_text(exp, "hash").unwrap_or("-"),
            opt_text(exp, "error_code"), got_class, got_status,
            v.hash.as_deref().unwrap_or("-"), got_code
        );

        if got_class != class_text(exp) {
            fails.push(format!("{id}: clase — {summary}"));
            continue;
        }
        match text(case, "mode") {
            "full" => {
                full += 1;
                let exp_status = if is_true(exp, "ok") { "verified" } else { "rejected" };
                if got_status != exp_status
                    || v.hash.as_deref() != opt_text(exp, "hash")
                    || got_code != opt_text(exp, "error_code")
                {
                    fails.push(format!("{id}: full — {summary}"));
                }
                if let Some(c) = exp.get("canon") {
                    check_canon(c, &canonicalize(input), id, &mut fails);
                }
            }
            "class" => class_only += 1,
            "gap:bigint" => {
                gaps += 1;
                // En un documento de vallas la brecha va en el bloque; la cabecera
                // lleva el marcador genérico de «bloques sin certificar».
                let bigint_block = v
                    .blocks
                    .iter()
                    .any(|b| b.verdict.error.as_ref().map(|e| e.code.as_str()) == Some(ERR_BIGINT));
                if got_status != "unsupported"
                    || v.hash.is_some()
                    || (got_code != Some(ERR_BIGINT) && !(got_code == Some("fenced-unsupported-block") && bigint_block))
                {
                    fails.push(format!("{id}: brecha bigint debe ser Unsupported sin hash — {summary}"));
                }
            }
            other => panic!("mode desconocido: {other}"),
        }
    }

    // El corpus no puede degradarse en silencio: paridad real y rechazos cubiertos.
    assert!(cases.len() >= 500, "corpus insuficiente: {}", cases.len());
    assert!(full >= 250, "casos de paridad completa insuficientes: {full}");
    assert_eq!(meta.get("cases").and_then(|c| match c { Value::Int(n) => Some(*n), _ => None }),
               Some(cases.len() as i64), "meta.cases no coincide con el corpus");
    if !fails.is_empty() {
        panic!(
            "{} divergencias Rust vs Python (de {} casos: full={full} class={class_only} gaps={gaps})\n{}",
            fails.len(),
            cases.len(),
            fails.iter().take(40).cloned().collect::<Vec<_>>().join("\n")
        );
    }
}

#[test]
fn float_canonical_form_matches_python_repr() {
    let g = goldens();
    let vectors = arr(&g, "floats");
    assert!(vectors.len() >= 3000, "fuzz de flotantes insuficiente: {}", vectors.len());
    let mut fails = Vec::new();
    for vector in vectors {
        let Value::Arr(pair) = vector else { panic!("vector de flotante inválido") };
        let (Value::Str(lit), Value::Str(expected)) = (&pair[0], &pair[1]) else { panic!() };
        let got = String::from_utf8(canon_json(&parse_json(lit).expect("literal válido")))
            .expect("UTF-8");
        if got != *expected {
            fails.push(format!("{lit} → {got} (Python: {expected})"));
        }
    }
    assert!(fails.is_empty(), "{} flotantes divergen:\n{}", fails.len(),
            fails.iter().take(20).cloned().collect::<Vec<_>>().join("\n"));
}

#[test]
fn json_canonical_form_matches_python_dumps() {
    let g = goldens();
    let vectors = arr(&g, "json_canon");
    assert!(vectors.len() >= 600, "fuzz de JSON insuficiente: {}", vectors.len());
    let mut fails = Vec::new();
    for vector in vectors {
        let Value::Arr(pair) = vector else { panic!("vector JSON inválido") };
        let (Value::Str(source), Value::Str(expected)) = (&pair[0], &pair[1]) else { panic!() };
        let got = String::from_utf8(canon_json(&parse_json(source).expect("JSON válido")))
            .expect("UTF-8");
        if got != *expected {
            fails.push(format!("{} → {} (Python: {})", &source[..source.len().min(90)], &got[..got.len().min(90)], &expected[..expected.len().min(90)]));
        }
    }
    assert!(fails.is_empty(), "{} documentos JSON divergen:\n{}", fails.len(),
            fails.iter().take(20).cloned().collect::<Vec<_>>().join("\n"));
}
