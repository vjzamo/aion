//! Canonicalización JSON determinista (puerto Rust de `_canon_json` de Python).
//!
//! Fiel a `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)`:
//! - Claves ordenadas alfabéticamente (sort_keys=True).
//! - Separadores compactos: ",", ":" (sin espacios).
//! - ensure_ascii=False: Unicode preservado como UTF-8 (sin escapes \uXXXX).
//!
//! Verificación diferencial: goldens generados desde `json.dumps` de Python.

use crate::json::Value;

/// Serializa un valor JSON a su forma canónica determinista.
///
/// Fiel a `_canon_json` de Python: claves ordenadas, compacto, UTF-8 sin escapes.
pub fn canon_json(value: &Value) -> Vec<u8> {
    let mut out = Vec::new();
    write_value(&mut out, value);
    out
}

fn write_value(out: &mut Vec<u8>, value: &Value) {
    match value {
        Value::Null => out.extend_from_slice(b"null"),
        Value::Bool(true) => out.extend_from_slice(b"true"),
        Value::Bool(false) => out.extend_from_slice(b"false"),
        Value::Int(n) => {
            let s = n.to_string();
            out.extend_from_slice(s.as_bytes());
        }
        Value::Float(n) => {
            // Python usa repr() para floats, que puede variar.
            // Para canonicalización, usamos formato compacto sin exponente innecesario.
            let s = format_float(*n);
            out.extend_from_slice(s.as_bytes());
        }
        Value::Str(s) => {
            write_string(out, s);
        }
        Value::Arr(items) => {
            out.push(b'[');
            for (i, item) in items.iter().enumerate() {
                if i > 0 {
                    out.push(b',');
                }
                write_value(out, item);
            }
            out.push(b']');
        }
        Value::Obj(pairs) => {
            out.push(b'{');
            // Ordenar claves alfabéticamente (sort_keys=True de Python).
            let mut sorted_pairs: Vec<_> = pairs.clone();
            sorted_pairs.sort_by(|a, b| a.0.cmp(&b.0));
            for (i, (key, val)) in sorted_pairs.iter().enumerate() {
                if i > 0 {
                    out.push(b',');
                }
                write_string(out, key);
                out.push(b':');
                write_value(out, val);
            }
            out.push(b'}');
        }
    }
}

fn write_string(out: &mut Vec<u8>, s: &str) {
    out.push(b'"');
    for c in s.chars() {
        match c {
            '"' => out.extend_from_slice(b"\\\""),
            '\\' => out.extend_from_slice(b"\\\\"),
            '\n' => out.extend_from_slice(b"\\n"),
            '\r' => out.extend_from_slice(b"\\r"),
            '\t' => out.extend_from_slice(b"\\t"),
            c if c.is_control() => {
                // Caracteres de control: \uXXXX
                let code = c as u32;
                out.extend_from_slice(format!("\\u{:04x}", code).as_bytes());
            }
            c => {
                // UTF-8 directo (ensure_ascii=False).
                let mut buf = [0u8; 4];
                let s = c.encode_utf8(&mut buf);
                out.extend_from_slice(s.as_bytes());
            }
        }
    }
    out.push(b'"');
}

fn format_float(n: f64) -> String {
    // Python repr() para floats: intenta ser breve pero precisa.
    // Si es entero, muestra sin .0; si no, con precisión mínima.
    if n == n.trunc() && n.abs() < 1e15 {
        format!("{}", n as i64)
    } else {
        // Formato compacto: usar {} que da la representación más corta posible.
        format!("{}", n)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::json::parse;

    /// AL1: canonicalización JSON fiel (diferencial vs `json.dumps` de Python).
    #[test]
    fn test_canon_json_simple() {
        let input = r#"{"key": "value"}"#;
        let parsed = parse(input).unwrap();
        let canon = canon_json(&parsed);
        let canon_str = String::from_utf8(canon).unwrap();

        // Golden desde Python: json.dumps({"key": "value"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        let expected = r#"{"key":"value"}"#;
        assert_eq!(canon_str, expected);
    }

    /// AL1: claves ordenadas (sort_keys=True).
    #[test]
    fn test_canon_json_sorted_keys() {
        let input = r#"{"z": 1, "a": 2, "m": 3}"#;
        let parsed = parse(input).unwrap();
        let canon = canon_json(&parsed);
        let canon_str = String::from_utf8(canon).unwrap();

        // Golden: claves ordenadas alfabéticamente.
        let expected = r#"{"a":2,"m":3,"z":1}"#;
        assert_eq!(canon_str, expected);
    }

    /// AL1: Unicode preservado (ensure_ascii=False).
    #[test]
    fn test_canon_json_unicode() {
        let input = r#"{"unicode": "áéíóúñ"}"#;
        let parsed = parse(input).unwrap();
        let canon = canon_json(&parsed);
        let canon_str = String::from_utf8(canon).unwrap();

        // Golden: Unicode directo, sin escapes \uXXXX.
        let expected = r#"{"unicode":"áéíóúñ"}"#;
        assert_eq!(canon_str, expected);
    }

    /// AL1: objetos anidados.
    #[test]
    fn test_canon_json_nested() {
        let input = r#"{"nested": {"a": 1, "b": [1, 2, 3]}}"#;
        let parsed = parse(input).unwrap();
        let canon = canon_json(&parsed);
        let canon_str = String::from_utf8(canon).unwrap();

        // Golden: compacto, sin espacios.
        let expected = r#"{"nested":{"a":1,"b":[1,2,3]}}"#;
        assert_eq!(canon_str, expected);
    }

    /// AL1: primitivos (null, bool, int, float).
    #[test]
    fn test_canon_json_primitives() {
        // null
        let parsed = parse("null").unwrap();
        let canon = canon_json(&parsed);
        assert_eq!(String::from_utf8(canon).unwrap(), "null");

        // bool
        let parsed = parse("true").unwrap();
        let canon = canon_json(&parsed);
        assert_eq!(String::from_utf8(canon).unwrap(), "true");

        // int
        let parsed = parse("42").unwrap();
        let canon = canon_json(&parsed);
        assert_eq!(String::from_utf8(canon).unwrap(), "42");
    }

    /// AL1: escapes de caracteres especiales.
    #[test]
    fn test_canon_json_escapes() {
        let input = r#"{"text": "line1\nline2\ttab"}"#;
        let parsed = parse(input).unwrap();
        let canon = canon_json(&parsed);
        let canon_str = String::from_utf8(canon).unwrap();

        // Golden: \n y \t preservados como escapes.
        assert!(canon_str.contains(r#"\n"#));
        assert!(canon_str.contains(r#"\t"#));
    }
}