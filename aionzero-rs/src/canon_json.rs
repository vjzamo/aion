//! Canonicalización JSON determinista (puerto Rust de `_canon_json` de Python).
//!
//! Fiel a `json.dumps(obj, sort_keys=True, separators=(",", ":"),
//! ensure_ascii=False)`:
//! - Claves ordenadas por punto de código; las duplicadas se reducen antes
//!   de serializar (la última gana — semántica de dict de Python).
//! - Separadores compactos y Unicode en crudo: solo se escapan `"`, `\` y los
//!   caracteres de control < U+0020.
//! - Flotantes escritos como `repr()` de Python (véase [`py_repr_f64`]).
//!
//! Verificación diferencial: `tests/differential_intake.rs` sobre goldens
//! generados desde Python, incluido un fuzz de miles de flotantes.

use core::cmp::Ordering;
use crate::json::Value;

/// Serializa un valor JSON a su forma canónica determinista.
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
        Value::Int(n) => out.extend_from_slice(n.to_string().as_bytes()),
        Value::Float(n) => out.extend_from_slice(py_repr_f64(*n).as_bytes()),
        Value::Str(s) => write_string(out, s),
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
            // Referencias ordenadas (sin clonar el árbol). El orden estable conserva
            // el orden original entre claves iguales → la última de cada run gana.
            let mut sorted: Vec<&(String, Value)> = pairs.iter().collect();
            sorted.sort_by(|a, b| a.0.cmp(&b.0));
            let mut written = 0usize;
            for (i, (k, v)) in sorted.iter().enumerate() {
                let last_of_run = sorted.get(i + 1).map_or(true, |next| &next.0 != k);
                if !last_of_run {
                    continue;
                }
                if written > 0 {
                    out.push(b',');
                }
                written += 1;
                write_string(out, k);
                out.push(b':');
                write_value(out, v);
            }
            out.push(b'}');
        }
    }
}

/// `json.dumps` con `ensure_ascii=False`: solo escapa `"`, `\` y controles.
fn write_string(out: &mut Vec<u8>, s: &str) {
    out.push(b'"');
    for c in s.chars() {
        match c {
            '"' => out.extend_from_slice(b"\\\""),
            '\\' => out.extend_from_slice(b"\\\\"),
            '\u{8}' => out.extend_from_slice(b"\\b"),
            '\u{c}' => out.extend_from_slice(b"\\f"),
            '\n' => out.extend_from_slice(b"\\n"),
            '\r' => out.extend_from_slice(b"\\r"),
            '\t' => out.extend_from_slice(b"\\t"),
            c if (c as u32) < 0x20 => {
                out.extend_from_slice(format!("\\u{:04x}", c as u32).as_bytes())
            }
            c => {
                let mut buf = [0u8; 4];
                out.extend_from_slice(c.encode_utf8(&mut buf).as_bytes());
            }
        }
    }
    out.push(b'"');
}

/// `repr()` de un float de Python (`json.dumps` lo usa tal cual).
///
/// Devuelve los dígitos mínimos que recuperan el double y `decpt` (el valor es
/// `0.dígitos × 10^decpt`), con la elección de Python cuando hay varios
/// candidatos de la misma longitud: el más cercano al valor exacto y, en
/// empate exacto, el de último dígito par. Rust (`{:e}`) coincide en la
/// longitud y en todos los casos salvo los empates exactos (medido: 8 de
/// 63.282 vectores de un fuzz contra `repr`), que se resuelven aquí con
/// aritmética exacta en vez de aproximarse.
pub fn py_repr_f64(x: f64) -> String {
    if x.is_nan() {
        return "NaN".to_string();
    }
    if x.is_infinite() {
        return if x > 0.0 { "Infinity" } else { "-Infinity" }.to_string();
    }
    let negative = x.is_sign_negative();
    let (digits, decpt) = shortest_digits(x.abs());
    let mut out = String::new();
    if negative {
        out.push('-');
    }
    if decpt > -4 && decpt <= 16 {
        if decpt <= 0 {
            out.push_str("0.");
            for _ in 0..(-decpt) {
                out.push('0');
            }
            out.push_str(&digits);
        } else if decpt as usize >= digits.len() {
            out.push_str(&digits);
            for _ in 0..(decpt as usize - digits.len()) {
                out.push('0');
            }
            out.push_str(".0");
        } else {
            let split = decpt as usize;
            out.push_str(&digits[..split]);
            out.push('.');
            out.push_str(&digits[split..]);
        }
    } else {
        out.push_str(&digits[..1]);
        if digits.len() > 1 {
            out.push('.');
            out.push_str(&digits[1..]);
        }
        out.push('e');
        let e = decpt - 1;
        if e < 0 {
            out.push('-');
        } else {
            out.push('+');
        }
        let mag = e.unsigned_abs();
        if mag < 10 {
            out.push('0');
        }
        out.push_str(&mag.to_string());
    }
    out
}

/// Dígitos mínimos de `x` (finito, ≥ 0) con la elección de Python.
/// Devuelve (dígitos sin ceros extremos, decpt, es_cero_negativo).
fn shortest_digits(x: f64) -> (String, i64) {
    // Rust da la longitud mínima y un candidato válido; sobre eso se decide.
    let sci = format!("{:e}", x); // p. ej. "1.2345e-7", "3e0", "0e0"
    let (mantissa, exp) = match sci.split_once('e') {
        Some(parts) => parts,
        None => return (sci, 1), // inalcanzable con {:e}
    };
    let all: String = mantissa.chars().filter(|c| *c != '.').collect();
    let trimmed = all.trim_end_matches('0');
    let digits = if trimmed.is_empty() { "0" } else { trimmed };
    let decpt: i64 = exp.parse().unwrap_or(0) + 1;
    if x == 0.0 {
        return ("0".to_string(), 1);
    }

    let n = digits.len();
    let candidate: u64 = digits.parse().expect("≤17 dígitos caben en u64");
    let q = decpt - n as i64; // valor del candidato = candidate·10^q
    let (m, k) = significand_pow2(x); // x = m·2^k exacto
    let roundtrips = |j: u64| -> bool {
        let mut d = j.to_string();
        while d.len() < n {
            d.insert(0, '0');
        }
        format!("{}e{}", d, q)
            .parse::<f64>()
            .map(|v| v.to_bits() == x.to_bits())
            .unwrap_or(false)
    };
    // Vecino válido a cada lado; entre los dos que rodean a x gana el más
    // cercano (empate exacto → último dígito par).
    let below = candidate > 1 && roundtrips(candidate - 1);
    let above = roundtrips(candidate + 1);
    let chosen = match cmp_exact(m, k as i64, candidate, q) {
        Ordering::Equal => candidate,
        Ordering::Less if below => closest_or_even(m, k as i64, candidate - 1, candidate, q),
        Ordering::Greater if above => closest_or_even(m, k as i64, candidate, candidate + 1, q),
        _ => candidate,
    };
    let mut d = chosen.to_string();
    let mut decpt = decpt;
    while d.len() > 1 && d.starts_with('0') {
        d.remove(0);
        decpt -= 1;
    }
    while d.len() > 1 && d.ends_with('0') {
        d.pop();
        decpt += 1;
    }
    (d, decpt)
}

/// Entre `a·10^q` y `b·10^q` (a < b, ambos recuperan x): el más cercano a x.
fn closest_or_even(m: u64, k: i64, a: u64, b: u64, q: i64) -> u64 {
    match cmp_exact(2 * m, k, a + b, q) {
        Ordering::Less => a,
        Ordering::Greater => b,
        Ordering::Equal if a % 2 == 0 => a,
        Ordering::Equal => b,
    }
}

/// `x = m·2^k` exacto (m entero, x finito > 0).
fn significand_pow2(x: f64) -> (u64, i32) {
    let bits = x.to_bits();
    let biased = ((bits >> 52) & 0x7ff) as i32;
    let frac = bits & ((1u64 << 52) - 1);
    if biased == 0 {
        (frac, -1074)
    } else {
        (frac | (1u64 << 52), biased - 1075)
    }
}

/// Comparación exacta de `m·2^k` con `j·10^q` (m, j > 0).
fn cmp_exact(m: u64, k: i64, j: u64, q: i64) -> Ordering {
    let (mo, vm) = strip_pow2(m);
    let (jo, vj) = strip_pow2(j);
    let el = k + vm;
    let er = vj + q;
    let s = el.min(er);
    let mut left = Big::from_u64(mo);
    left.shl((el - s) as usize);
    let mut right = Big::from_u64(jo);
    right.shl((er - s) as usize);
    if q < 0 {
        left.mul_pow5((-q) as u32);
    } else {
        right.mul_pow5(q as u32);
    }
    left.cmp(&right)
}

fn strip_pow2(mut v: u64) -> (u64, i64) {
    let mut n: i64 = 0;
    while v % 2 == 0 {
        v /= 2;
        n += 1;
    }
    (v, n)
}

/// Entero arbitrario (little-endian, base 2^32): lo mínimo para comparar con
/// exactura al resolver empates de flotantes. Sin dependencias (criterio R1).
#[derive(Clone, PartialEq, Eq)]
struct Big(Vec<u32>);

impl Big {
    fn from_u64(v: u64) -> Big {
        let mut b = Big(vec![v as u32, (v >> 32) as u32]);
        b.trim();
        b
    }

    fn trim(&mut self) {
        while self.0.len() > 1 && *self.0.last().unwrap() == 0 {
            self.0.pop();
        }
    }

    fn shl(&mut self, bits: usize) {
        let (words, rem) = (bits / 32, bits % 32);
        if rem > 0 {
            let mut carry = 0u64;
            for w in &mut self.0 {
                let cur = ((*w as u64) << rem) | carry;
                *w = cur as u32;
                carry = cur >> 32;
            }
            if carry > 0 {
                self.0.push(carry as u32);
            }
        }
        if words > 0 {
            let mut v = vec![0u32; words];
            v.extend_from_slice(&self.0);
            self.0 = v;
        }
    }

    fn mul_pow5(&mut self, n: u32) {
        for _ in 0..n {
            let mut carry = 0u64;
            for w in &mut self.0 {
                let cur = *w as u64 * 5 + carry;
                *w = cur as u32;
                carry = cur >> 32;
            }
            if carry > 0 {
                self.0.push(carry as u32);
            }
        }
    }
}

impl PartialOrd for Big {
    fn partial_cmp(&self, other: &Self) -> Option<Ordering> {
        Some(self.cmp(other))
    }
}

impl Ord for Big {
    fn cmp(&self, other: &Self) -> Ordering {
        if self.0.len() != other.0.len() {
            return self.0.len().cmp(&other.0.len());
        }
        for (a, b) in self.0.iter().rev().zip(other.0.iter().rev()) {
            if a != b {
                return a.cmp(b);
            }
        }
        Ordering::Equal
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::json::parse_json;

    fn canon(text: &str) -> String {
        String::from_utf8(canon_json(&parse_json(text).unwrap())).unwrap()
    }

    /// AL1: canonicalización JSON fiel (diferencial vs `json.dumps` de Python).
    #[test]
    fn test_canon_json_simple() {
        assert_eq!(canon(r#"{"key": "value"}"#), r#"{"key":"value"}"#);
    }

    /// AL1: claves ordenadas (sort_keys=True).
    #[test]
    fn test_canon_json_sorted_keys() {
        assert_eq!(canon(r#"{"z": 1, "a": 2, "m": 3}"#), r#"{"a":2,"m":3,"z":1}"#);
    }

    /// Orden por punto de código (como compara cadenas Python), no por locale.
    #[test]
    fn test_canon_json_sorted_by_code_point() {
        assert_eq!(
            canon(r#"{"é": 1, "z": 2, "a": 3, "Z": 4}"#),
            r#"{"Z":4,"a":3,"z":2,"é":1}"#
        );
    }

    /// Claves duplicadas: la última gana y el canonical queda sin duplicados.
    #[test]
    fn test_canon_json_duplicate_keys_last_wins() {
        assert_eq!(canon(r#"{"a": 1, "b": 0, "a": 2}"#), r#"{"a":2,"b":0}"#);
    }

    /// AL1: Unicode preservado (ensure_ascii=False).
    #[test]
    fn test_canon_json_unicode() {
        assert_eq!(canon(r#"{"unicode": "áéíóúñ"}"#), r#"{"unicode":"áéíóúñ"}"#);
        assert_eq!(canon(r#""😀""#), "\"😀\"");
    }

    /// AL1: objetos anidados.
    #[test]
    fn test_canon_json_nested() {
        assert_eq!(
            canon(r#"{"nested": {"a": 1, "b": [1, 2, 3]}}"#),
            r#"{"nested":{"a":1,"b":[1,2,3]}}"#
        );
        assert_eq!(canon("[]"), "[]");
        assert_eq!(canon("{}"), "{}");
    }

    /// AL1: primitivos (null, bool, int).
    #[test]
    fn test_canon_json_primitives() {
        assert_eq!(canon("null"), "null");
        assert_eq!(canon("true"), "true");
        assert_eq!(canon("false"), "false");
        assert_eq!(canon("42"), "42");
        assert_eq!(canon("-7"), "-7");
        assert_eq!(canon("0"), "0");
        assert_eq!(canon("-0"), "0");
    }

    /// Escapes exactos de Python: \b y \f abreviados, DEL y controles C1 en crudo.
    #[test]
    fn test_canon_json_escapes() {
        assert_eq!(canon(r#""\b\f\n\r\t""#), r#""\b\f\n\r\t""#);
        assert_eq!(canon("\"\\\"\\\\ \""), "\"\\\"\\\\ \"");
        assert_eq!(canon(r#""\u0001""#), r#""\u0001""#);
        assert_eq!(canon("\"\u{7f}\""), "\"\u{7f}\"");
        assert_eq!(canon("\"\u{85}\""), "\"\u{85}\"");
    }

    /// Flotantes con la disposición de `repr()` de Python.
    #[test]
    fn test_py_repr_layout() {
        let cases: &[(f64, &str)] = &[
            (0.0, "0.0"),
            (-0.0, "-0.0"),
            (1.0, "1.0"),
            (-1.5, "-1.5"),
            (100000.0, "100000.0"),
            (0.1, "0.1"),
            (0.3 - 0.2, "0.09999999999999998"),
            (0.0001, "0.0001"),
            (0.00001, "1e-05"),
            (1e15, "1000000000000000.0"),
            (1e16, "1e+16"),
            (9007199254740992.0, "9007199254740992.0"),
            (123456789012345680.0, "1.2345678901234568e+17"),
            (1e21, "1e+21"),
            (1e-7, "1e-07"),
            (1.5e300, "1.5e+300"),
            (5e-324, "5e-324"),
            (f64::MAX, "1.7976931348623157e+308"),
            (f64::NAN, "NaN"),
            (f64::INFINITY, "Infinity"),
            (f64::NEG_INFINITY, "-Infinity"),
        ];
        for (x, expected) in cases {
            assert_eq!(py_repr_f64(*x), *expected, "repr({:?})", x);
        }
    }

    /// El literal pierde su forma: `1e5` y `1.0` se canonizan igual (float).
    #[test]
    fn test_canon_json_float_literals() {
        assert_eq!(canon(r#"{"a": 1e5, "b": 1.0, "c": 100000.0}"#), r#"{"a":100000.0,"b":1.0,"c":100000.0}"#);
        assert_eq!(canon("1e400"), "Infinity");
        assert_eq!(canon("NaN"), "NaN");
    }
}
