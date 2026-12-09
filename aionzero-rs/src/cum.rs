//! Puerto de `_build_cum` (changelog XV, slice 1): construcción
//! determinista del texto cumulativo.
//!
//! Fuente única de verdad: `aionzero/store.py::_build_cum` (Python
//! CONGELADO). Semántica portada fielmente:
//! - líneas `@use` → zona de imports (dedupe, orden de primera inserción);
//! - líneas `typ ` → zona de tipos (dedupe, orden de primera inserción);
//! - líneas `@cap` → unión de capacidades (ordenada; `@cap` malformado se
//!   descarta SIN ir a bodies — fidelidad exacta del Python);
//! - resto → bodies (tal cual, incl. líneas vacías);
//! - salida: cabecera + uses + typs + (cap_line) + "\n" + bodies + "\n".
//!
//! Verificación diferencial byte-idéntica: `tests/goldens.json`
//! (criterio R4 del changelog XV).

use std::collections::BTreeSet;

/// Cabecera del módulo cumulativo (= `CUM_HEADER` de store.py).
pub const CUM_HEADER: &str = "#aion 1\n@mod zero/cum\n";

/// Construye el texto cumulativo. Determinista: mismas units → mismo
/// texto → (en el Python completo) mismo hash.
pub fn build_cum(units: &[String]) -> String {
    let mut uses: Vec<String> = vec![];
    let mut typs: Vec<String> = vec![];
    let mut bodies: Vec<String> = vec![];
    let mut caps: BTreeSet<String> = BTreeSet::new(); // sorted() de Python
    for u in units {
        for line in u.split('\n') {
            if line.starts_with("@use") {
                if !uses.iter().any(|x| x == line) {
                    uses.push(line.to_string());
                }
            } else if line.starts_with("typ ") {
                if !typs.iter().any(|x| x == line) {
                    typs.push(line.to_string());
                }
            } else if line.starts_with("@cap") {
                let inner = line["@cap".len()..].trim();
                if inner.starts_with('{') && inner.ends_with('}') && inner.len() >= 2 {
                    for c in inner[1..inner.len() - 1].split(',') {
                        let c = c.trim();
                        if !c.is_empty() {
                            caps.insert(c.to_string());
                        }
                    }
                }
            } else {
                bodies.push(line.to_string());
            }
        }
    }
    let mut header = String::from(CUM_HEADER);
    let all: Vec<&str> = uses.iter().chain(typs.iter()).map(|s| s.as_str()).collect();
    header.push_str(&all.join("\n"));
    if !caps.is_empty() {
        let cap_line =
            format!("@cap {{{}}}", caps.iter().map(|s| s.as_str())
                .collect::<Vec<_>>().join(", "));
        header.push('\n');
        header.push_str(&cap_line);
    }
    header.push('\n');
    header.push_str(&bodies.join("\n"));
    header.push('\n');
    header
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn determinismo() {
        let units = vec![
            "@use std/core@1 (add)\nfn f : (i64) -> i64 &{} = $1\n".to_string(),
        ];
        assert_eq!(build_cum(&units), build_cum(&units));
    }

    #[test]
    fn empty_units() {
        // cabecera sola + las dos líneas finales del formato Python
        assert_eq!(build_cum(&[]), "#aion 1\n@mod zero/cum\n\n\n");
    }
}