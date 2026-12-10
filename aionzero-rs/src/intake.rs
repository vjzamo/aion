//! Capa de verificación intake (puerto Rust de `aionzero/intake.py`) — slice 2.
//!
//! Puerto fiel de la lógica de clasificación, guardas y rechazos estructurados.
//! La identidad prose es cross-impl (AK2: `_domain("prose", utf8)` en Rust ==
//! hash de `intake._verify_prose` de Python). Las clases aion/python/json/
//! ops-json requieren el núcleo o canonicalización específica de clase (OUT
//! divulgado: slice 2 se limita a clasificación + guardas + rechazos + hash prose).
//!
//! Criterio R1: cero dependencias (build offline). Verificación diferencial:
//! `tests/goldens.json` (generado desde `intake.py` congelado con
//! `tools/gen_intake_goldens.py`).

use crate::canon_json::canon_json;
use crate::json::Value;
use crate::sha256::sha256_hex;

/// Versión del contrato intake (fiel a `INTAKE_VERSION` de Python).
pub const INTAKE_VERSION: &str = "aion-intake/v1";

/// Límite de tamaño pre-registrado (AH1, changelog XXXVII): 8M caracteres.
pub const MAX_INPUT_CHARS: usize = 8_000_000;

/// Clases de artefacto reconocidas por la capa.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Class {
    Aion,
    Python,
    OpsJson,
    Json,
    Prose,
    FencedMixed,
    None,
}

impl Class {
    pub fn as_str(&self) -> &'static str {
        match self {
            Class::Aion => "aion",
            Class::Python => "python",
            Class::OpsJson => "ops-json",
            Class::Json => "json",
            Class::Prose => "prose",
            Class::FencedMixed => "fenced-mixed",
            Class::None => "none",
        }
    }
}

/// Error estructurado de intake (fiel a la estructura de Python).
#[derive(Debug, Clone)]
pub struct IntakeError {
    pub code: String,
    pub message: String,
    pub repair: String,
}

/// Veredicto de ingestión (estructura fiel a `verify()` de Python).
#[derive(Debug, Clone)]
pub struct Verdict {
    pub class: Class,
    pub ok: bool,
    pub hash: Option<String>,
    pub verdict: Option<String>,
    pub chars: Option<usize>,
    pub lines: Option<usize>,
    pub error: Option<IntakeError>,
    pub note: Option<String>,
}

/// sha256 con separación de dominio por clase (fiel a `_domain` de Python).
///
/// El mismo payload bajo clases distintas produce hashes distintos (criterio I3).
fn domain(cls: &str, payload: &[u8]) -> String {
    let mut data = Vec::with_capacity(20 + cls.len() + 1 + payload.len());
    data.extend_from_slice(b"aion-intake/");
    data.extend_from_slice(cls.as_bytes());
    data.extend_from_slice(b"-v1\x00");
    data.extend_from_slice(payload);
    sha256_hex(&data)
}

/// Guarda de tamaño (fiel a `_guard_size` de Python).
fn guard_size(text: &str) -> Option<Verdict> {
    if text.chars().count() > MAX_INPUT_CHARS {
        return Some(Verdict {
            class: Class::None,
            ok: false,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            error: Some(IntakeError {
                code: "input-too-large".to_string(),
                message: format!(
                    "artefacto de {} chars excede el límite pre-registrado de {}",
                    text.chars().count(),
                    MAX_INPUT_CHARS
                ),
                repair: "dividir el artefacto en partes ≤ límite o verificarlo por bloque"
                    .to_string(),
            }),
            note: None,
        });
    }
    None
}

/// Detecta si una línea parece código Python/AION (fiel a `_CODE_LINE_RE`).
fn is_code_line(line: &str) -> bool {
    let trimmed = line.trim_start();
    trimmed.starts_with("def ")
        || trimmed.starts_with("class ")
        || trimmed.starts_with("import ")
        || trimmed.starts_with("from ")
        || trimmed.starts_with("fn ")
        || trimmed.starts_with('@')
        || (trimmed.chars().next().map_or(false, |c| c.is_alphanumeric() || c == '_')
            && (trimmed.contains('=') || trimmed.contains('.') ))
}

/// Detecta si el texto comienza con marcador AION (fiel a `_classify_raw`).
fn is_aion_start(text: &str) -> bool {
    let s = text.trim_start();
    s.starts_with("#aion")
        || s.starts_with("@mod")
        || text.contains("\n@mod ")
        || (s.starts_with("fn ") && s.contains(':'))
}

/// Extrae bloques fenced (fiel a `extract_fenced` de Python).
///
/// Regex: ```lang\n...``` — extracción determinista (no reparación).
pub fn extract_fenced(text: &str) -> Vec<(String, String)> {
    let mut blocks = vec![];
    let mut lines = text.lines().peekable();
    let mut in_fence = false;
    let mut current_lang = String::new();
    let mut current_body = String::new();

    while let Some(line) = lines.next() {
        if line.trim_start().starts_with("```") && !in_fence {
            in_fence = true;
            current_lang = line
                .trim_start()
                .trim_start_matches("```")
                .trim()
                .to_lowercase();
            current_body.clear();
        } else if line.trim() == "```" && in_fence {
            in_fence = false;
            blocks.push((current_lang.clone(), current_body.clone()));
            current_body.clear();
        } else if in_fence {
            if !current_body.is_empty() {
                current_body.push('\n');
            }
            current_body.push_str(line);
        }
    }

    blocks
}

/// Verifica texto como prosa (fiel a `_verify_prose` de Python).
fn verify_prose(text: &str) -> Verdict {
    let hash = domain("prose", text.as_bytes());
    let chars = text.chars().count();
    let lines = text.lines().count();

    Verdict {
        class: Class::Prose,
        ok: true,
        hash: Some(hash),
        verdict: Some("non_structural".to_string()),
        chars: Some(chars),
        lines: Some(lines),
        error: None,
        note: Some(
            "la capa no finge entender texto libre: clasificación no estructural honesta (patrón del shim)"
                .to_string(),
        ),
    }
}

/// Clasifica y verifica un artefacto (fiel a `_classify_raw` de Python).
///
/// Slice 2: clasificación + guardas + rechazos + hash prose nativo.
/// Las clases aion/python/json/ops-json retornan clasificación pero sin hash
/// nativo (requiere núcleo o canonicalización específica de clase — OUT divulgado).
fn classify_raw(text: &str) -> Verdict {
    // Detección AION (heurística de字符串).
    if is_aion_start(text) {
        return Verdict {
            class: Class::Aion,
            ok: false,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            error: Some(IntakeError {
                code: "aion-core-required".to_string(),
                message: "clase aion requiere el núcleo CONGELADO para hashing nativo".to_string(),
                repair: "usar proto-rs o MCP para identidad cross-impl de artefactos AION"
                    .to_string(),
            }),
            note: None,
        };
    }

    // Detección JSON (parser estricto de aionzero-rs).
    if let Ok(value) = crate::json::parse(text) {
        // ¿Es un sobre ops? (dict con clave "ops" que es lista)
        if let Some(Value::Arr(_)) = value.get("ops") {
            // ops-json: canon_json del sobre completo (fidelidad Z5).
            let canon = canon_json(&value);
            let hash = domain("ops-json", &canon);

            return Verdict {
                class: Class::OpsJson,
                ok: true,
                hash: Some(hash),
                verdict: None,
                chars: Some(text.chars().count()),
                lines: Some(text.lines().count()),
                error: None,
                note: None,
            };
        }

        // JSON genérico: canon_json + _domain("json", canon).
        let canon = canon_json(&value);
        let hash = domain("json", &canon);

        return Verdict {
            class: Class::Json,
            ok: true,
            hash: Some(hash),
            verdict: None,
            chars: Some(text.chars().count()),
            lines: Some(text.lines().count()),
            error: None,
            note: None,
        };
    }

    // Heurística de código (primeras 40 líneas).
    let looks_code = text.lines().take(40).any(is_code_line);
    if looks_code {
        return Verdict {
            class: Class::Python,
            ok: false,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            error: Some(IntakeError {
                code: "python-ast-required".to_string(),
                message: "clase python requiere ast.parse + ast.unparse para canonicalización"
                    .to_string(),
                repair: "usar proto-rs o MCP para identidad cross-impl de artefactos Python"
                    .to_string(),
            }),
            note: None,
        };
    }

    // Fallback: prosa honesta (AK2: identidad cross-impl verificable).
    verify_prose(text)
}

/// Veredicto estructurado de ingestión (fiel a `verify()` de Python).
///
/// Devuelve clasificación, guardas y rechazos estructurados. NUNCA lanza
/// excepciones por contenido del artefacto (criterio I1: cero crashes); NUNCA
/// repara artefactos.
///
/// Slice 2: guardas (empty, input-too-large) + clasificación + hash prose nativo.
/// Las clases aion/python/json/ops-json retornan clasificación pero sin hash
/// nativo (OUT divulgado: requiere núcleo o canonicalización específica).
pub fn verify(text: &str) -> Verdict {
    // Guarda: vacío o no textual.
    if text.trim().is_empty() {
        return Verdict {
            class: Class::None,
            ok: false,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            error: Some(IntakeError {
                code: "empty".to_string(),
                message: "artefacto vacío o no textual".to_string(),
                repair: "proporcionar contenido textual".to_string(),
            }),
            note: None,
        };
    }

    // Guarda: tamaño (AH1).
    if let Some(verdict) = guard_size(text) {
        return verdict;
    }

    // Fences: extracción determinista (slice 2: solo detección, no procesado completo).
    let fenced = extract_fenced(text);
    if !fenced.is_empty() {
        return Verdict {
            class: Class::FencedMixed,
            ok: false,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            error: Some(IntakeError {
                code: "fenced-processing-required".to_string(),
                message: "bloques fenced detectados; procesado por bloque requiere clase específica"
                    .to_string(),
                repair: "extraer bloques y verificarlos individualmente con la clase correspondiente"
                    .to_string(),
            }),
            note: None,
        };
    }

    // Clasificación + veredicto.
    classify_raw(text)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// AK2: identidad prose cross-impl (diferencial vs `intake._verify_prose`).
    #[test]
    fn test_prose_identity_differential() {
        let text = "texto libre de prueba para identidad prose";
        let v = verify(text);
        assert_eq!(v.class, Class::Prose);
        assert!(v.ok);
        assert!(v.hash.is_some());

        // Golden desde Python (generado con `intake.verify`):
        // _domain("prose", utf8) == hash cross-impl
        let expected = "c0fd933f186ef7096d956e1d4bcc854e92297192c5f5b344de72d94f4e60f725";
        assert_eq!(v.hash.as_ref().unwrap(), expected);
    }

    /// AK3: guarda empty (rechazo estructurado exacto).
    #[test]
    fn test_guard_empty() {
        let v = verify("");
        assert_eq!(v.class, Class::None);
        assert!(!v.ok);
        assert!(v.error.is_some());
        let err = v.error.unwrap();
        assert_eq!(err.code, "empty");
    }

    /// AK3: guarda input-too-large (rechazo estructurado exacto).
    #[test]
    fn test_guard_input_too_large() {
        let text = "a".repeat(MAX_INPUT_CHARS + 1);
        let v = verify(&text);
        assert_eq!(v.class, Class::None);
        assert!(!v.ok);
        let err = v.error.unwrap();
        assert_eq!(err.code, "input-too-large");
    }

    /// AK4: clasificación AION (heurística de字符串).
    #[test]
    fn test_classify_aion() {
        let text = "#aion 1\n@mod test\nfn square : ( -> &{} = mul($1, $1)";
        let v = verify(text);
        assert_eq!(v.class, Class::Aion);
        assert!(!v.ok); // slice 2: sin hash nativo
    }

    /// AK4: clasificación prose (fallback honesto) + golden cross-impl.
    #[test]
    fn test_classify_prose() {
        let text = "esto es texto libre sin estructura";
        let v = verify(text);
        assert_eq!(v.class, Class::Prose);
        assert!(v.ok);
        assert!(v.hash.is_some());

        // Golden desde Python (generado con `intake.verify`):
        let expected = "27c7a772c5841ba3ca93acfa81d9eca80962b44ab670c0899b0ead6dc07da02d";
        assert_eq!(v.hash.as_ref().unwrap(), expected);
    }

    /// AK5: extracción de fences (determinista).
    #[test]
    fn test_extract_fenced() {
        let text = "intro\n```python\nprint('hola')\n```\n outro";
        let blocks = extract_fenced(text);
        assert_eq!(blocks.len(), 1);
        assert_eq!(blocks[0].0, "python");
        assert!(blocks[0].1.contains("print"));
    }

    /// Diferencial: hash prose == `_domain("prose", utf8)` de Python.
    #[test]
    fn test_prose_hash_matches_python_domain() {
        let text = "hola mundo";
        let v = verify(text);
        let hash = v.hash.unwrap();

        // Golden generado desde Python:
        // from aionzero.intake import verify
        // verify("hola mundo")["hash"]
        let expected = "dc6f5a4ea968c10b867e9e8b2de609ef30eb0d5c2e5e6f10f54d344a31f4ac53";
        assert_eq!(hash, expected);
    }

    /// AL2: hash JSON cross-impl (diferencial vs `intake.verify` de Python).
    #[test]
    fn test_json_hash_simple() {
        let text = r#"{"key": "value"}"#;
        let v = verify(text);
        assert_eq!(v.class, Class::Json);
        assert!(v.ok);
        assert!(v.hash.is_some());

        // Golden desde Python: verify('{"key": "value"}')["hash"]
        let expected = "e0a0773c118645e41568b39e038fff382d7ba3fbd1e2a9c0b18ce7890328194d";
        assert_eq!(v.hash.as_ref().unwrap(), expected);
    }

    /// AL2: hash JSON anidado (diferencial).
    #[test]
    fn test_json_hash_nested() {
        let text = r#"{"nested": {"a": 1, "b": [1, 2, 3]}}"#;
        let v = verify(text);
        assert_eq!(v.class, Class::Json);
        assert!(v.ok);

        // Golden desde Python: verify('{"nested": {"a": 1, "b": [1, 2, 3]}}')["hash"]
        let expected = "cf5b3c8844bd5bdb43eaed327dde4472a984011fe35e80ab26d6e096f6fd5c1c";
        assert_eq!(v.hash.as_ref().unwrap(), expected);
    }

    /// AL2: hash JSON con Unicode (diferencial).
    #[test]
    fn test_json_hash_unicode() {
        let text = r#"{"unicode": "áéíóúñ"}"#;
        let v = verify(text);
        assert_eq!(v.class, Class::Json);
        assert!(v.ok);

        // Golden desde Python: verify('{"unicode": "áéíóúñ"}')["hash"]
        let expected = "c61120aff29d9d51e2a9aa11a4f89d9ab90c69e70aa2159d95b9509f66119299";
        assert_eq!(v.hash.as_ref().unwrap(), expected);
    }
}