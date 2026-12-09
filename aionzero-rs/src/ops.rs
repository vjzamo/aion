//! Puerto fiel del contrato de ops `zero-ops/v1.1` (changelog XV, slice 1).
//!
//! Fuente única de verdad: `aionzero/ops.py` (Python CONGELADO). Este
//! puerto replica `validate_op`, `_require_ref` y `_validate_c` con
//! mensajes BYTE-IDÉNTICOS (verificación diferencial: `tests/goldens.json`
//! generado desde el Python congelado — criterios R3 del changelog XV).
//!
//! Formato Python reproducido: `repr` de str entre comillas simples con
//! escapes; listas renderizadas como `['a', 'b']` (comilla + coma +
//! espacio); `None`/`True`/`False` para null/bool. La validación es
//! ESTRUCTURAL (los tipos de `src` no se chequean aquí — igual que en el
//! Python congelado: lo verifica el apply vía parse del núcleo).

use crate::json::Value;

/// Las 6 ops del contrato, ordenadas (= `sorted(_REQUIRED)` de Python).
const KINDS: [&str; 6] = ["add", "call", "list", "query", "remove", "replace"];

/// repr de Python para str: comillas simples, escape de `'`, `\` y
/// controles básicos. (Corpus de ops: ASCII/español — no reproduces
/// escapes de no-imprimibles exóticos; declarado en el changelog XV.)
fn py_str_repr(s: &str) -> String {
    let mut out = String::from("'");
    for c in s.chars() {
        match c {
            '\'' => out.push_str("\\'"),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            _ => out.push(c),
        }
    }
    out.push('\'');
    out
}

/// repr de Python para cualquier [`Value`] (ramas alcanzables desde
/// `op.get("op")`: str/None/int/float/bool/list/dict).
pub fn py_repr(v: &Value) -> String {
    match v {
        Value::Null => "None".to_string(),
        Value::Bool(true) => "True".to_string(),
        Value::Bool(false) => "False".to_string(),
        Value::Int(i) => i.to_string(),
        Value::Float(f) => {
            if f.is_finite() && f.fract() == 0.0 {
                format!("{:.1}", f) // Python: 3.0 → "3.0"
            } else {
                format!("{f}")
            }
        }
        Value::Str(s) => py_str_repr(s),
        Value::Arr(a) => {
            let inner: Vec<String> = a.iter().map(py_repr).collect();
            format!("[{}]", inner.join(", "))
        }
        Value::Obj(p) => {
            let inner: Vec<String> = p.iter()
                .map(|(k, v)| format!("{}: {}", py_str_repr(k), py_repr(v)))
                .collect();
            format!("{{{}}}", inner.join(", "))
        }
    }
}

/// `str(sorted([...]))` de Python para una lista de strings ya ordenada.
fn py_str_list(items: &[&str]) -> String {
    let inner: Vec<String> = items.iter().map(|s| py_str_repr(s)).collect();
    format!("[{}]", inner.join(", "))
}

/// Campos requeridos por kind (= `_REQUIRED` de Python).
fn required(kind: &str) -> &'static [&'static str] {
    match kind {
        "add" | "replace" => &["src"],
        "call" => &["args"],
        _ => &[],
    }
}

/// El kind requiere referencia hash/name (= `_REF_KINDS` de Python).
fn ref_kind(kind: &str) -> bool {
    matches!(kind, "replace" | "remove" | "call" | "query")
}

/// hash válido: `#`-prefijo o ≥8 chars hex minúsculas (fiel a
/// `_require_ref` del Python congelado).
fn hash_ok(s: &str) -> bool {
    s.starts_with('#')
        || (s.len() >= 8
            && s.chars().all(|c| c.is_ascii_digit() || ('a'..='f').contains(&c)))
}

/// Puerto de `_require_ref` (devuelve Some(mensaje) si inválida).
fn require_ref(op: &Value, kind: &str) -> Option<String> {
    let has_hash = op.has("hash");
    let has_name = op.has("name");
    if !has_hash && !has_name {
        return Some(format!("op {} requiere 'hash' o 'name'", kind));
    }
    if has_hash && has_name {
        return None; // permitido: coherencia hash↔nombre la verifica el apply
    }
    if let Some(h) = op.get("hash") {
        // Python: `h is not None and (not isinstance(h, str) or ...)`
        if !matches!(h, Value::Null) {
            match h {
                Value::Str(s) if hash_ok(s) => {}
                _ => return Some(
                    "hash debe ser #hex como el devuelto por add".to_string()),
            }
        }
    }
    if let Some(n) = op.get("name") {
        if !matches!(n, Value::Null) && !matches!(n, Value::Str(_)) {
            return Some("name debe ser una cadena".to_string());
        }
    }
    None
}

/// Puerto de `_validate_c`: validación recursiva de nodos `$c` (v1.1).
fn validate_c(node: &Value, where_: &str) -> Option<String> {
    match node {
        Value::Obj(_) => {
            if let Some(c) = node.get("$c") {
                let ok = match c {
                    Value::Arr(a) => {
                        a.len() == 2
                            && matches!(&a[0], Value::Str(_))
                            && matches!(&a[1], Value::Arr(_))
                    }
                    _ => false,
                };
                if !ok {
                    return Some(format!(
                        "{}: '$c' debe ser [nombre, [args]], \
                         p. ej. {{\"$c\": [\"Circle\", [3.0]]}}",
                        where_));
                }
                if let Value::Arr(a) = c {
                    if let Value::Arr(fields) = &a[1] {
                        for (i, x) in fields.iter().enumerate() {
                            if let Some(err) =
                                validate_c(x, &format!("{}.$c[1][{}]", where_, i))
                            {
                                return Some(err);
                            }
                        }
                    }
                }
                None
            } else {
                Some(format!(
                    "{}: dict sin '$c' no soportado — valores ADT: \
                     {{\"$c\": [\"Ctor\", [args]]}}",
                    where_))
            }
        }
        Value::Arr(a) => {
            for (i, x) in a.iter().enumerate() {
                if let Some(err) = validate_c(x, &format!("{}[{}]", where_, i)) {
                    return Some(err);
                }
            }
            None
        }
        _ => None,
    }
}

/// Puerto de `validate_op`: None si la op es válida, Some(mensaje) con el
/// error estructurado byte-idéntico al Python congelado.
pub fn validate_op(op: &Value) -> Option<String> {
    if !matches!(op, Value::Obj(_)) {
        return Some("op debe ser un objeto JSON".to_string());
    }
    let kind_val = op.get("op");
    let kind: String = match kind_val {
        Some(Value::Str(s)) if KINDS.contains(&s.as_str()) => s.clone(),
        _ => {
            return Some(format!(
                "op desconocida: {} (válidas: {})",
                py_repr(kind_val.unwrap_or(&Value::Null)),
                py_str_list(&KINDS)))
        }
    };
    let req = required(&kind);
    let mut missing: Vec<&str> =
        req.iter().filter(|k| !op.has(k)).copied().collect();
    missing.sort();
    if !missing.is_empty() {
        return Some(format!("op {} requiere campos: {}", kind, py_str_list(&missing)));
    }
    let mut allowed: Vec<String> =
        req.iter().map(|s| s.to_string()).collect();
    allowed.push("op".to_string());
    if ref_kind(&kind) {
        allowed.push("hash".to_string());
        allowed.push("name".to_string());
    }
    let mut extra: Vec<String> = op.keys()
        .into_iter()
        .filter(|k| !allowed.iter().any(|a| a == k))
        .collect();
    extra.sort();
    if !extra.is_empty() {
        let refs: Vec<&str> = extra.iter().map(|s| s.as_str()).collect();
        return Some(format!(
            "op {} tiene campos inesperados: {}", kind, py_str_list(&refs)));
    }
    if ref_kind(&kind) {
        if let Some(err) = require_ref(op, &kind) {
            return Some(err);
        }
    }
    if kind == "call" {
        let args = op.get("args").expect("args existe (requerido)");
        let arr = match args {
            Value::Arr(a) => a,
            _ => return Some("args debe ser una lista JSON".to_string()),
        };
        for (i, a) in arr.iter().enumerate() {
            if let Some(err) = validate_c(a, &format!("args[{}]", i)) {
                return Some(err);
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::json::parse;

    #[test]
    fn py_repr_fiabilidad() {
        assert_eq!(py_repr(&parse("null").unwrap()), "None");
        assert_eq!(py_repr(&parse("5").unwrap()), "5");
        assert_eq!(py_repr(&parse("3.0").unwrap()), "3.0");
        assert_eq!(py_repr(&parse("true").unwrap()), "True");
        // repr de Python: comilla simple interna → escapada con backslash
        assert_eq!(py_repr(&parse("\"a'b\"").unwrap()), "'a\\'b'");
        assert_eq!(py_repr(&parse("\"a\\\"b\"").unwrap()), "'a\"b'");
        assert_eq!(py_str_list(&["src"]), "['src']");
        assert_eq!(py_str_list(&KINDS),
                   "['add', 'call', 'list', 'query', 'remove', 'replace']");
    }

    #[test]
    fn hash_formato() {
        assert!(hash_ok("#abc"));
        assert!(hash_ok("0123456789abcdef"));
        assert!(hash_ok("abcdef0123456789"));
        assert!(!hash_ok("zzz"));
        assert!(!hash_ok("0123456"));     // 7 chars < 8
        assert!(!hash_ok("0123456789ABCDEF")); // mayúsculas no
    }
}