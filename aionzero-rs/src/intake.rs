//! Capa de verificación intake (puerto Rust de `aionzero/intake.py`) — slices 2–3,
//! revisión de paridad XLIII.
//!
//! Regla del puerto: **nunca se emite un hash que no esté verificado como
//! idéntico al de la implementación Python.** Donde el puerto no puede
//! certificar (clases `python`/`aion`, replay de un sobre ops, enteros fuera de
//! i64), el veredicto es [`Status::Unsupported`]: NO es un rechazo del
//! artefacto y no lleva hash.
//!
//! Identidad cross-impl verificada (goldens generados desde Python por
//! `tools/gen_intake_goldens.py`, comprobados en `tests/differential_intake.rs`):
//! - `prose`, `json` y documentos de vallas compuestos solo por bloques de esas
//!   clases: clase, estado, código de error y hash idénticos;
//! - `ops-json`: rechazos `ops-envelope`/`bad_op` idénticos; el resto es
//!   `Unsupported` (la validación completa exige el replay en `HashStore`).
//!
//! Criterio R1: cero dependencias (build offline).

use crate::canon_json::canon_json;
use crate::json::{self, JsonError, Value};
use crate::ops::validate_op;
use crate::sha256::{to_hex, Sha256};

/// Versión del contrato intake (fiel a `INTAKE_VERSION` de Python).
pub const INTAKE_VERSION: &str = "aion-intake/v1";

/// Límite de tamaño pre-registrado (AH1, changelog XXXVII): 8M caracteres.
pub const MAX_INPUT_CHARS: usize = 8_000_000;

// Códigos de los veredictos `Unsupported` del puerto (no existen en Python).
pub const ERR_PYTHON_AST: &str = "python-ast-required";
pub const ERR_AION_CORE: &str = "aion-core-required";
pub const ERR_OPS_REPLAY: &str = "ops-replay-requires-core";
pub const ERR_BIGINT: &str = "bigint-unsupported";
pub const ERR_FENCED_UNSUPPORTED: &str = "fenced-unsupported-block";

const REPAIR_USE_PYTHON: &str =
    "verificar con la implementación Python (aionzero.intake) o el servidor MCP";

const NON_UTF8_MSG: &str = "texto no representable en UTF-8 (surrogates sueltos \
                            — p. ej. escapes \\udXXXX huérfanos)";
const NON_UTF8_REPAIR: &str = "re-emitir el artefacto como texto UTF-8 válido";
const PROSE_NOTE: &str = "la capa no finge entender texto libre: clasificación no \
                          estructural honesta (patrón del shim)";

/// Clases de artefacto reconocidas por la capa (mismas cadenas que Python).
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Class {
    Aion,
    Python,
    OpsJson,
    Json,
    Prose,
    /// `verify`: documento de vallas con bloques de clases distintas a python.
    FencedMixed,
    /// `canonicalize`: documento de vallas (cualquiera que sean sus bloques).
    Fenced,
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
            Class::Fenced => "fenced",
            Class::None => "none",
        }
    }
}

/// Qué puede certificar ESTE puerto sobre el artefacto.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Status {
    /// Artefacto válido, con hash idéntico al de la implementación Python.
    Verified,
    /// Rechazo estructurado: el artefacto es inválido (mismo código que Python).
    Rejected,
    /// El puerto no puede verificar (requiere núcleo/AST de Python o excede un
    /// límite del puerto). No es un rechazo del artefacto y no lleva hash.
    Unsupported,
}

/// Error estructurado de intake (misma forma que el de Python).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct IntakeError {
    pub code: String,
    pub message: String,
    pub repair: String,
}

/// Veredicto de un bloque dentro de un documento de vallas.
#[derive(Debug, Clone)]
pub struct BlockVerdict {
    pub index: usize,
    pub lang: String,
    pub verdict: Verdict,
}

/// Veredicto de ingestión (campos comparables con `verify()` de Python).
#[derive(Debug, Clone)]
pub struct Verdict {
    pub class: Class,
    pub status: Status,
    pub hash: Option<String>,
    /// Solo en prosa: `"non_structural"`.
    pub verdict: Option<String>,
    /// Solo en prosa (metadata de Python).
    pub chars: Option<usize>,
    /// Solo en prosa (metadata de Python).
    pub lines: Option<usize>,
    pub canonical_bytes: Option<usize>,
    /// Solo en documentos de vallas.
    pub blocks: Vec<BlockVerdict>,
    pub error: Option<IntakeError>,
    pub note: Option<String>,
}

impl Verdict {
    fn base(class: Class, status: Status) -> Verdict {
        Verdict {
            class,
            status,
            hash: None,
            verdict: None,
            chars: None,
            lines: None,
            canonical_bytes: None,
            blocks: Vec::new(),
            error: None,
            note: None,
        }
    }

    fn rejected(class: Class, code: &str, message: &str, repair: &str) -> Verdict {
        let mut v = Verdict::base(class, Status::Rejected);
        v.error = Some(IntakeError {
            code: code.to_string(),
            message: message.to_string(),
            repair: repair.to_string(),
        });
        v
    }

    fn unsupported(class: Class, code: &str, message: &str) -> Verdict {
        Verdict::rejected(class, code, message, REPAIR_USE_PYTHON).with_status(Status::Unsupported)
    }

    fn with_status(mut self, status: Status) -> Verdict {
        self.status = status;
        self
    }
}

/// Resultado de [`canonicalize`] (campos comparables con Python).
#[derive(Debug, Clone)]
pub struct Canonical {
    pub class: Class,
    pub status: Status,
    pub canonical: Option<String>,
    pub hash: Option<String>,
    pub blocks: Option<Vec<Canonical>>,
    pub note: Option<String>,
    pub error: Option<IntakeError>,
}

// ---------------------------------------------------------------- texto (Python)

/// Espacio blanco según `str.isspace()` de Python: la propiedad White_Space más
/// los separadores de archivo U+001C..U+001F (Rust no los recorta con `trim`).
fn is_py_space(c: char) -> bool {
    matches!(c, '\x1c'..='\x1f') || c.is_whitespace()
}

/// `not text.strip()` de Python.
fn is_blank(text: &str) -> bool {
    text.trim_matches(is_py_space).is_empty()
}

fn is_word(c: char) -> bool {
    c == '_' || c.is_alphanumeric()
}

/// Puerto de `_CODE_LINE_RE`: `^\s*(def |class |import |from |fn |@|\w[\w\.]*\s*=)`.
fn is_code_line(line: &str) -> bool {
    let t = line.trim_start_matches(is_py_space);
    if ["def ", "class ", "import ", "from ", "fn "]
        .iter()
        .any(|p| t.starts_with(p))
        || t.starts_with('@')
    {
        return true;
    }
    let mut it = t.char_indices().peekable();
    match it.next() {
        Some((_, c)) if is_word(c) => {}
        _ => return false,
    }
    while let Some(&(i, c)) = it.peek() {
        if is_word(c) || c == '.' {
            it.next();
        } else {
            return t[i..].trim_start_matches(is_py_space).starts_with('=');
        }
    }
    false
}

/// `any(_CODE_LINE_RE.match(ln) for ln in text.splitlines()[:40])`.
///
/// `splitlines()` de Python corta en más puntos que `lines()` de Rust
/// (`\r`, `\v`, `\f`, U+001C–U+001E, U+0085, U+2028`, U+2029).
fn looks_like_code(text: &str) -> bool {
    // Bucle sobre BYTES (sin crear slices por carácter): un artefacto grande de
    // una sola línea se recorre entero antes de saber que solo tiene una línea.
    let b = text.as_bytes();
    let (mut i, mut start, mut seen) = (0usize, 0usize, 0usize);
    while i < b.len() {
        let c = b[i];
        let (boundary, len) = if c < 0x80 {
            (
                matches!(c, b'\n' | b'\r' | 0x0b | 0x0c | 0x1c | 0x1d | 0x1e),
                1usize,
            )
        } else if c == 0xc2 && b.get(i + 1) == Some(&0x85) {
            (true, 2)
        } else if c == 0xe2
            && b.get(i + 1) == Some(&0x80)
            && matches!(b.get(i + 2), Some(0xa8 | 0xa9))
        {
            (true, 3)
        } else {
            (false, utf8_len(c))
        };
        if boundary {
            if is_code_line(&text[start..i]) {
                return true;
            }
            seen += 1;
            if seen == 40 {
                return false;
            }
            i += len;
            if c == b'\r' && b.get(i) == Some(&b'\n') {
                i += 1;
            }
            start = i;
        } else {
            i += len;
        }
    }
    seen < 40 && is_code_line(&text[start..])
}

/// Longitud UTF-8 a partir del byte inicial (el texto es UTF-8 válido).
fn utf8_len(first: u8) -> usize {
    match first {
        0xc0..=0xdf => 2,
        0xe0..=0xef => 3,
        _ => 4,
    }
}

/// Puerto de `_AION_DEF_RE` sobre el texto ya recortado: `^fn \w+\s*:`.
fn is_aion_def(s: &str) -> bool {
    let rest = match s.strip_prefix("fn ") {
        Some(r) => r,
        None => return false,
    };
    let name: usize = rest
        .chars()
        .take_while(|c| is_word(*c))
        .map(char::len_utf8)
        .sum();
    name > 0 && rest[name..].trim_start_matches(is_py_space).starts_with(':')
}

fn is_aion_start(text: &str) -> bool {
    let s = text.trim_start_matches(is_py_space);
    s.starts_with("#aion") || s.starts_with("@mod") || text.contains("\n@mod ") || is_aion_def(s)
}

/// Extrae bloques (lenguaje, cuerpo) de vallas con tres acentos graves, en orden.
///
/// Puerto fiel del regex de Python: apertura = tres acentos + lenguaje
/// `[a-zA-Z0-9_+*-]*` + espacios/tabuladores + salto de línea (obligatorio);
/// cierre = la PRIMERA aparición posterior de tres acentos, esté donde esté.
/// El cuerpo conserva su salto de línea final. Extracción, nunca reparación.
pub fn extract_fenced(text: &str) -> Vec<(String, String)> {
    let b = text.as_bytes();
    let mut out = Vec::new();
    let mut from = 0usize;
    while let Some(start) = text[from..].find("```").map(|p| p + from) {
        let mut i = start + 3;
        let lang_start = i;
        while i < b.len()
            && (b[i].is_ascii_alphanumeric() || matches!(b[i], b'_' | b'+' | b'*' | b'-'))
        {
            i += 1;
        }
        let lang = &text[lang_start..i];
        while i < b.len() && matches!(b[i], b' ' | b'\t') {
            i += 1;
        }
        if i < b.len() && b[i] == b'\r' {
            i += 1;
        }
        if i >= b.len() || b[i] != b'\n' {
            from = start + 1; // apertura inválida: el regex probaría desde el siguiente byte
            continue;
        }
        i += 1;
        match text[i..].find("```").map(|p| p + i) {
            Some(close) => {
                out.push((lang.to_lowercase(), text[i..close].to_string()));
                from = close + 3;
            }
            None => break,
        }
    }
    out
}

// ------------------------------------------------------------------- dominio

fn feed_domain(h: &mut Sha256, cls: &str) {
    h.update(b"aion-intake/");
    h.update(cls.as_bytes());
    h.update(b"-v1\x00");
}

/// sha256 con separación de dominio por clase (fiel a `_domain` de Python), en
/// streaming: sin copiar el payload. El mismo payload bajo clases distintas
/// produce hashes distintos (criterio I3).
fn domain(cls: &str, payload: &[u8]) -> String {
    let mut h = Sha256::new();
    feed_domain(&mut h, cls);
    h.update(payload);
    to_hex(&h.finalize())
}

/// `_domain("fenced", "\x00".join(hashes))`.
fn domain_joined(cls: &str, parts: &[String]) -> String {
    let mut h = Sha256::new();
    feed_domain(&mut h, cls);
    for (i, p) in parts.iter().enumerate() {
        if i > 0 {
            h.update(b"\x00");
        }
        h.update(p.as_bytes());
    }
    to_hex(&h.finalize())
}

/// Guarda de tamaño (fiel a `_guard_size` de Python). `len()` de Python cuenta
/// puntos de código: se cuentan solo cuando los bytes ya superan el límite.
fn guard_size(text: &str) -> Option<Verdict> {
    if text.len() <= MAX_INPUT_CHARS {
        return None; // bytes ≥ caracteres: no hace falta contar
    }
    let n = text.chars().count();
    if n <= MAX_INPUT_CHARS {
        return None;
    }
    Some(Verdict::rejected(
        Class::None,
        "input-too-large",
        &format!(
            "artefacto de {} chars excede el límite pre-registrado de {}",
            n, MAX_INPUT_CHARS
        ),
        "dividir el artefacto en partes ≤ límite o verificarlo por bloque",
    ))
}

fn too_complex(class: Class) -> Verdict {
    Verdict::rejected(
        class,
        "input-too-complex",
        "anidación excesiva para el verificador (límite de recursión)",
        "reducir la anidación o dividir el artefacto en partes verificables",
    )
}

// ------------------------------------------------------------- clasificación

fn truncate(s: &str, n: usize) -> String {
    s.chars().take(n).collect()
}

fn verify_prose(text: &str) -> Verdict {
    let mut v = Verdict::base(Class::Prose, Status::Verified);
    v.hash = Some(domain("prose", text.as_bytes()));
    v.verdict = Some("non_structural".to_string());
    v.chars = Some(text.chars().count());
    v.lines = Some(text.matches('\n').count() + 1); // text.count("\n") + 1
    v.note = Some(PROSE_NOTE.to_string());
    v
}

/// Sobre ops: rechazos de forma idénticos a Python; el resto no se certifica.
fn verify_ops_json(value: &Value) -> Verdict {
    let ops = match value.get("ops") {
        Some(Value::Arr(items)) => items,
        _ => {
            return Verdict::rejected(
                Class::OpsJson,
                "ops-envelope",
                "'ops' debe ser una lista JSON",
                r#"sobre válido: {"ops": [ … ]} (zero-ops/v1.1)"#,
            )
        }
    };
    for op in ops {
        if let Some(err) = validate_op(op) {
            return Verdict::rejected(
                Class::OpsJson,
                "bad_op",
                &truncate(&err, 200),
                "corrige el formato de la operación",
            );
        }
    }
    Verdict::unsupported(
        Class::OpsJson,
        ERR_OPS_REPLAY,
        "la validación completa de un sobre ops exige el replay en HashStore (sombra) \
         y el núcleo CONGELADO",
    )
}

/// Puerto de `_classify_raw`. El segundo elemento lleva el JSON canónico cuando
/// la clase es `json`, para que `canonicalize` no tenga que reparsear.
fn classify_raw(text: &str) -> Verdict {
    classify_raw_with_canon(text).0
}

fn classify_raw_with_canon(text: &str) -> (Verdict, Option<Vec<u8>>) {
    if is_aion_start(text) {
        return (
            Verdict::unsupported(
                Class::Aion,
                ERR_AION_CORE,
                "clase aion requiere el núcleo CONGELADO (parse + Program.load + module_hash)",
            ),
            None,
        );
    }

    // Gramática de json.loads, para que la CLASE coincida con Python.
    let scanned = match json::scan(text, true) {
        Ok(scanned) => Some(scanned),
        Err(JsonError::TooDeep) => return (too_complex(Class::None), None),
        Err(_) => None, // no es JSON
    };
    // Python: `obj is not None` — un «null» top-level no cuenta como JSON.
    if let Some((value, nonfatal)) = scanned.filter(|(v, _)| !matches!(v, Value::Null)) {
        let is_ops = matches!(&value, Value::Obj(_) if value.get("ops").is_some());
        let class = if is_ops { Class::OpsJson } else { Class::Json };
        if is_ops {
            // Python valida la forma del sobre (ops-envelope, bad_op) ANTES de
            // canonicalizar; lo que decide el replay posterior no se certifica.
            return (verify_ops_json(&value), None);
        }
        if let Some(defect) = nonfatal {
            return (
                match defect {
                    // Python conserva el sustituto y falla al codificar a UTF-8.
                    JsonError::LoneSurrogate => Verdict::rejected(
                        class,
                        "non-utf8-text",
                        NON_UTF8_MSG,
                        NON_UTF8_REPAIR,
                    ),
                    // Python lo acepta con precisión arbitraria; aquí no se
                    // certifica (nunca un hash distinto del suyo).
                    _ => Verdict::unsupported(
                        class,
                        ERR_BIGINT,
                        "entero fuera del rango i64: el puerto no puede canonizarlo",
                    ),
                },
                None,
            );
        }
        let canon = canon_json(&value);
        let mut v = Verdict::base(Class::Json, Status::Verified);
        v.hash = Some(domain("json", &canon));
        v.canonical_bytes = Some(canon.len());
        return (v, Some(canon));
    }

    if looks_like_code(text) {
        return (
            Verdict::unsupported(
                Class::Python,
                ERR_PYTHON_AST,
                "clase python requiere ast.parse + ast.unparse",
            ),
            None,
        );
    }
    (verify_prose(text), None)
}


// ------------------------------------------------------------------- API

/// Veredicto estructurado de ingestión (fiel a `verify()` de Python).
///
/// Nunca lanza ni entra en pánico por contenido del artefacto (criterio I1) y
/// nunca repara. Lo que este puerto no puede certificar sale como
/// [`Status::Unsupported`], sin hash (véase la cabecera del módulo).
pub fn verify(text: &str) -> Verdict {
    if is_blank(text) {
        return Verdict::rejected(
            Class::None,
            "empty",
            "artefacto vacío o no textual",
            "proporcionar contenido textual",
        );
    }
    if let Some(v) = guard_size(text) {
        return v;
    }
    // Comprobación previa barata: la mayoría de artefactos no tienen vallas.
    if text.contains("```") {
        let fenced = extract_fenced(text);
        if !fenced.is_empty() {
            return verify_fenced(&fenced);
        }
    }
    classify_raw(text)
}

/// Puerto del bloque de vallas de `verify()`: cada bloque se verifica por su
/// clase (`py`/`python` explícito → clase python), la clase del documento es
/// `python` si todos los bloques lo son y si no `fenced-mixed`, y el hash es
/// `_domain("fenced", "\x00".join(hashes_de_bloques))` — sólo si todos los
/// bloques están verificados; un documento rechazado no lleva identidad (C1).
fn verify_fenced(blocks: &[(String, String)]) -> Verdict {
    let mut out = Vec::with_capacity(blocks.len());
    let (mut all_python, mut hashes) = (true, Vec::new());
    let mut any_unsupported = false;
    let mut any_rejected = false;
    for (i, (lang, body)) in blocks.iter().enumerate() {
        let v = if lang == "py" || lang == "python" {
            Verdict::unsupported(
                Class::Python,
                ERR_PYTHON_AST,
                "clase python requiere ast.parse + ast.unparse",
            )
        } else {
            classify_raw(body)
        };
        all_python &= v.class == Class::Python;
        match v.status {
            Status::Verified => hashes.push(v.hash.clone().unwrap_or_default()),
            Status::Unsupported => any_unsupported = true,
            Status::Rejected => any_rejected = true,
        }
        out.push(BlockVerdict {
            index: i,
            lang: if lang.is_empty() { "none".to_string() } else { lang.clone() },
            verdict: v,
        });
    }
    let class = if all_python { Class::Python } else { Class::FencedMixed };
    // Con bloques sin certificar, el hash de Python incluiría hashes que aquí
    // no existen: no se emite ninguno. Con bloques rechazados el documento
    // queda Rejected y Python omite la clave `hash` (C1, XLV): tampoco se emite.
    let hash = if any_unsupported || any_rejected || hashes.is_empty() {
        None
    } else {
        Some(domain_joined("fenced", &hashes))
    };
    // Python no pone error en la cabecera de un documento de vallas: los
    // errores van en cada bloque. Aquí solo se marca el estado que Python no
    // tiene (bloques sin certificar por este puerto).
    let error = any_unsupported.then(|| IntakeError {
        code: ERR_FENCED_UNSUPPORTED.to_string(),
        message: "el documento contiene bloques que este puerto no puede verificar \
                  (ver blocks[])"
            .to_string(),
        repair: REPAIR_USE_PYTHON.to_string(),
    });
    let status = if any_unsupported {
        Status::Unsupported
    } else if any_rejected {
        Status::Rejected
    } else {
        Status::Verified
    };
    let mut v = Verdict::base(class, status);
    v.hash = hash;
    v.blocks = out;
    v.error = error;
    v
}

/// Texto canónico determinista (puerto de `canonicalize()` de Python).
///
/// - `json`: JSON canónico · `prose`: `canonical = None` (veredicto honesto);
/// - vallas: canonicalización por bloque, clase `fenced` (sin anidación posible:
///   un cuerpo termina en la primera aparición de tres acentos, que sería la
///   apertura de la siguiente valla);
/// - `python`/`aion` y sobres ops: [`Status::Unsupported`].
///
/// Nunca lanza ni modifica el artefacto (criterio I1).
pub fn canonicalize(text: &str) -> Canonical {
    if is_blank(text) {
        return failed(
            Class::None,
            Status::Rejected,
            IntakeError {
                code: "empty".to_string(),
                message: "artefacto vacío o no textual".to_string(),
                repair: "proporcionar contenido textual".to_string(),
            },
        );
    }
    if let Some(v) = guard_size(text) {
        return failed(Class::None, v.status, v.error.expect("guarda con error"));
    }
    let fenced = if text.contains("```") {
        extract_fenced(text)
    } else {
        Vec::new()
    };
    if !fenced.is_empty() {
        let blocks: Vec<Canonical> = fenced
            .iter()
            .map(|(_, body)| canonicalize(body))
            .collect();
        let status = if blocks.iter().any(|b| b.status == Status::Unsupported) {
            Status::Unsupported
        } else if blocks.iter().any(|b| b.status == Status::Rejected) {
            Status::Rejected
        } else {
            Status::Verified
        };
        return Canonical {
            class: Class::Fenced,
            status,
            canonical: None,
            hash: None,
            blocks: Some(blocks),
            note: Some(
                "canonicalización por bloque (slice 1); el hash del documento completo \
                 lo da verify()"
                    .to_string(),
            ),
            error: None,
        };
    }
    let (v, canon) = classify_raw_with_canon(text);
    match v.status {
        Status::Verified => {
            let mut c = Canonical {
                class: v.class,
                status: Status::Verified,
                canonical: None,
                hash: None, // Python no incluye hash al canonicalizar prosa
                blocks: None,
                note: None,
                error: None,
            };
            if v.class == Class::Prose {
                c.note = Some("la prosa no tiene forma canónica (veredicto honesto)".to_string());
            } else if let Some(bytes) = canon {
                c.canonical = Some(String::from_utf8(bytes).expect("canon_json da UTF-8 válido"));
                c.hash = v.hash.clone();
            }
            c
        }
        status => failed(
            v.class,
            status,
            v.error.expect("todo veredicto no verificado lleva error"),
        ),
    }
}

fn failed(class: Class, status: Status, error: IntakeError) -> Canonical {
    Canonical {
        class,
        status,
        canonical: None,
        hash: None,
        blocks: None,
        note: None,
        error: Some(error),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn json_hash(text: &str) -> Option<String> {
        verify(text).hash
    }

    // ------------------------------------------------ prosa (identidad AK2)

    #[test]
    fn test_prose_identity_differential() {
        let v = verify("texto libre de prueba para identidad prose");
        assert_eq!((v.class, v.status), (Class::Prose, Status::Verified));
        // Golden desde Python: verify(...)["hash"]
        assert_eq!(v.hash.as_deref(), Some("c0fd933f186ef7096d956e1d4bcc854e92297192c5f5b344de72d94f4e60f725"));
        assert_eq!(v.verdict.as_deref(), Some("non_structural"));
    }

    #[test]
    fn test_prose_hash_matches_python_domain() {
        assert_eq!(
            json_hash("hola mundo").as_deref(),
            Some("dc6f5a4ea968c10b867e9e8b2de609ef30eb0d5c2e5e6f10f54d344a31f4ac53")
        );
        assert_eq!(
            json_hash("esto es texto libre sin estructura").as_deref(),
            Some("27c7a772c5841ba3ca93acfa81d9eca80962b44ab670c0899b0ead6dc07da02d")
        );
    }

    /// Metadata de prosa fiel: `chars = len(text)`, `lines = text.count("\n") + 1`.
    #[test]
    fn test_prose_metadata_matches_python() {
        let v = verify("uno\ndos\n");
        assert_eq!((v.chars, v.lines), (Some(8), Some(3)));
        let v = verify("uno\ndos");
        assert_eq!((v.chars, v.lines), (Some(7), Some(2)));
    }

    /// Regresión (XLIII): la heurística de código era más amplia que la de
    /// Python y clasificaba como python una frase con punto: «In 2026 … grew.»
    #[test]
    fn test_prose_with_period_is_prose() {
        let v = verify("In 2026 the AI sector grew.");
        assert_eq!((v.class, v.status), (Class::Prose, Status::Verified));
        assert_eq!(&v.hash.as_deref().unwrap()[..12], "1e03987fc3ad");
        // Lo que Python sí toma como código:
        assert!(is_code_line("x = 1"));
        assert!(is_code_line("  a.b.c = f()"));
        assert!(is_code_line("x == 1"));
        assert!(!is_code_line("nota: esto no es asignación"));
        assert!(!is_code_line("1.5 por ciento"));
        assert!(is_code_line("@decorador"));
        assert!(is_code_line("from x import y"));
        assert!(!is_code_line("define esto"));
    }

    // --------------------------------------------------- JSON (identidad AL2)

    #[test]
    fn test_json_hash_simple() {
        assert_eq!(
            json_hash(r#"{"key": "value"}"#).as_deref(),
            Some("e0a0773c118645e41568b39e038fff382d7ba3fbd1e2a9c0b18ce7890328194d")
        );
    }

    #[test]
    fn test_json_hash_nested() {
        assert_eq!(
            json_hash(r#"{"nested": {"a": 1, "b": [1, 2, 3]}}"#).as_deref(),
            Some("cf5b3c8844bd5bdb43eaed327dde4472a984011fe35e80ab26d6e096f6fd5c1c")
        );
    }

    #[test]
    fn test_json_hash_unicode() {
        assert_eq!(
            json_hash(r#"{"unicode": "áéíóúñ"}"#).as_deref(),
            Some("c61120aff29d9d51e2a9aa11a4f89d9ab90c69e70aa2159d95b9509f66119299")
        );
    }

    /// Regresión (XLIII): divergencias de clase y de canon que el puerto tenía.
    #[test]
    fn test_json_class_follows_json_loads() {
        // Python: `obj is not None` → «null» top-level NO es JSON (es prosa).
        let v = verify("null");
        assert_eq!((v.class, v.status), (Class::Prose, Status::Verified));
        // Literales no finitos: Python los acepta como JSON.
        let v = verify("NaN");
        assert_eq!((v.class, v.status), (Class::Json, Status::Verified));
        // Lo que json.loads rechaza no es JSON (cae a prosa).
        for text in [r#"{"a": 1,}"#, r#"{"n": 01}"#, r#"{"n": 1.e5}"#] {
            assert_eq!(verify(text).class, Class::Prose, "{:?}", text);
        }
        let raw_tab = "{\"a\": \"\t\"}";
        assert_eq!(verify(raw_tab).class, Class::Prose);
    }

    /// El hash de un float coincide con Python (canon con repr()).
    #[test]
    fn test_json_float_hash_matches_python() {
        // Golden desde Python: verify('{"a": 1.0, "b": 1e5, "c": 1e21, "d": 1e-7}')["hash"]
        assert_eq!(
            json_hash(r#"{"a": 1.0, "b": 1e5, "c": 1e21, "d": 1e-7}"#).as_deref(),
            Some("24243f2f669d82e469de02fc797366b79c3be4dc016097acafd3bc3402ac443d")
        );
        // Empate exacto (…25 admite .2 y .3): Python elige el último dígito par.
        // Golden desde Python: json.dumps(json.loads("1000000000000000.25")) == "1000000000000000.2"
        assert_eq!(
            canonicalize(r#"{"x": 1000000000000000.25}"#).canonical.as_deref(),
            Some(r#"{"x":1000000000000000.2}"#)
        );
    }

    /// Un entero fuera de i64 NO produce hash (Python sí tiene uno): fail-closed.
    #[test]
    fn test_bigint_is_unsupported_not_a_foreign_hash() {
        let v = verify(r#"{"n": 12345678901234567890123}"#);
        assert_eq!((v.class, v.status), (Class::Json, Status::Unsupported));
        assert!(v.hash.is_none());
        assert_eq!(v.error.unwrap().code, ERR_BIGINT);
    }

    /// Sustituto huérfano: mismo rechazo estructurado que Python.
    #[test]
    fn test_lone_surrogate_is_non_utf8_rejection() {
        let v = verify(r#"["\ud800"]"#);
        assert_eq!((v.class, v.status), (Class::Json, Status::Rejected));
        assert!(v.hash.is_none());
        assert_eq!(v.error.unwrap().code, "non-utf8-text");
    }

    /// Anidación extrema: rechazo estructurado, nunca desbordamiento de pila.
    #[test]
    fn test_deep_nesting_is_a_structured_rejection() {
        let v = verify(&"[".repeat(500_000));
        assert_eq!((v.class, v.status), (Class::None, Status::Rejected));
        assert_eq!(v.error.unwrap().code, "input-too-complex");
    }

    // -------------------------------------------------------------- guardas

    #[test]
    fn test_guard_empty() {
        let v = verify("");
        assert_eq!((v.class, v.status), (Class::None, Status::Rejected));
        assert_eq!(v.error.unwrap().code, "empty");
        // Python recorta U+001C..U+001F como espacio en blanco.
        assert_eq!(verify("\x1c").status, Status::Rejected);
    }

    #[test]
    fn test_guard_input_too_large() {
        let v = verify(&"a".repeat(MAX_INPUT_CHARS + 1));
        assert_eq!(v.error.unwrap().code, "input-too-large");
        // 2M «ñ» = 4M bytes pero 2M caracteres: por debajo del límite.
        assert_eq!(verify(&"ñ".repeat(2_000_000)).status, Status::Verified);
    }

    // ------------------------------------------------ clases sin núcleo

    #[test]
    fn test_classify_aion_is_unsupported() {
        let v = verify("#aion 1\n@mod test\nfn square : (Int) -> Int &{} = mul($1, $1)");
        assert_eq!((v.class, v.status), (Class::Aion, Status::Unsupported));
        assert!(v.hash.is_none());
        assert!(is_aion_start("fn square: ( -> Int"));
        assert!(!is_aion_start("fn esto es prosa: realmente"));
        assert!(is_aion_start("\n@mod x"));
    }

    #[test]
    fn test_classify_python_is_unsupported() {
        let v = verify("def add(a, b):\n    return a + b");
        assert_eq!((v.class, v.status), (Class::Python, Status::Unsupported));
        assert_eq!(v.error.unwrap().code, ERR_PYTHON_AST);
    }

    // ------------------------------------------------------------------ ops

    #[test]
    fn test_ops_envelope_not_a_list_is_rejected_like_python() {
        let v = verify(r#"{"ops": 5}"#);
        assert_eq!((v.class, v.status), (Class::OpsJson, Status::Rejected));
        assert_eq!(v.error.unwrap().code, "ops-envelope");
    }

    #[test]
    fn test_ops_bad_op_matches_python_message() {
        let v = verify(r#"{"ops": [{"op": "bogus"}]}"#);
        assert_eq!((v.class, v.status), (Class::OpsJson, Status::Rejected));
        let e = v.error.unwrap();
        assert_eq!(e.code, "bad_op");
        assert_eq!(
            e.message,
            "op desconocida: 'bogus' (válidas: ['add', 'call', 'list', 'query', 'remove', 'replace'])"
        );
        assert_eq!(e.repair, "corrige el formato de la operación");
    }

    /// Un sobre de forma válida NO se da por bueno: falta el replay (núcleo).
    #[test]
    fn test_ops_valid_shape_is_unsupported_not_accepted() {
        let v = verify(r#"{"ops": [{"op": "list"}]}"#);
        assert_eq!((v.class, v.status), (Class::OpsJson, Status::Unsupported));
        assert!(v.hash.is_none());
        assert_eq!(v.error.unwrap().code, ERR_OPS_REPLAY);
    }

    // --------------------------------------------------------------- vallas

    #[test]
    fn test_extract_fenced() {
        let blocks = extract_fenced("intro\n```python\nprint('hola')\n```\n outro");
        assert_eq!(blocks, vec![("python".to_string(), "print('hola')\n".to_string())]);

        // Apertura en mitad de línea y cuerpo con salto de línea final.
        assert_eq!(
            extract_fenced("intro con ```python\nprint(1)\n``` y sigue"),
            vec![("python".to_string(), "print(1)\n".to_string())]
        );
        // Cierre = primera aparición, aunque no ocupe una línea.
        assert_eq!(extract_fenced("```\nabc```def\n```"), vec![("".to_string(), "abc".to_string())]);
        // El lenguaje solo admite [a-zA-Z0-9_+*-]; sin salto de línea no hay valla.
        assert!(extract_fenced("```python title=x\ncode\n```").is_empty());
        assert!(extract_fenced("```python```").is_empty());
        // Sin cierre no hay valla.
        assert!(extract_fenced("```python\nprint(1)").is_empty());
        assert!(extract_fenced("sin acentos").is_empty());
    }

    /// Documento de vallas con bloques json/prose: hash idéntico al de Python.
    #[test]
    fn test_fenced_supported_blocks_match_python() {
        let v = verify("```json\n{\"b\": 1, \"a\": 2}\n```");
        assert_eq!((v.class, v.status), (Class::FencedMixed, Status::Verified));
        assert_eq!(v.hash.as_deref(), Some("e6b74c584f450ffa4885fe7ceb46cceb54c69ea8edfd05639924a5f36fcb2af1"));
        assert_eq!(v.blocks.len(), 1);
        assert_eq!(v.blocks[0].lang, "json");
        assert_eq!(v.blocks[0].verdict.hash.as_deref(), Some("00d22606361e4ed81459d8d02d3ca353c964a6b6e76835d2a5ba505fd3c192f2"));

        let v = verify("```json\n{\"b\": 1, \"a\": 2}\n```\n```text\nhola\n```\n");
        assert_eq!(v.hash.as_deref(), Some("119195ac1f1169758df930f3c6a4ce3c6e1924d0736b822e1dc4a8abf23e9c91"));
        assert_eq!(v.blocks.len(), 2);
    }

    /// Con bloques python el puerto no certifica: clase fiel, sin hash, y NO es
    /// un rechazo del artefacto.
    #[test]
    fn test_fenced_python_block_is_unsupported() {
        let v = verify("```python\nprint(1)\n```");
        assert_eq!(v.class, Class::Python); // Python: todos los bloques son python
        assert_eq!(v.status, Status::Unsupported);
        assert!(v.hash.is_none());
        assert_eq!(v.blocks[0].verdict.class, Class::Python);
    }

    #[test]
    fn test_fenced_rejected_block() {
        let v = verify("```json\n{\"ops\": 5}\n```\n```text\nhola\n```");
        assert_eq!(v.status, Status::Rejected);
        // XLV (C1): documento Rejected → sin identidad de documento, igual que
        // Python (antes este test exigía hash porque Python lo daba; se alinea).
        assert!(v.hash.is_none());
        assert_eq!(
            v.blocks[0].verdict.error.as_ref().unwrap().code.as_str(),
            "ops-envelope"
        );
    }

    // --------------------------------------------------------- canonicalize

    #[test]
    fn test_canonicalize_json() {
        let c = canonicalize(r#"{"b": 1, "a": 2}"#);
        assert_eq!((c.class, c.status), (Class::Json, Status::Verified));
        assert_eq!(c.canonical.as_deref(), Some(r#"{"a":2,"b":1}"#));
        assert_eq!(c.hash.as_deref(), json_hash(r#"{"b": 1, "a": 2}"#).as_deref());
        assert_eq!(canonicalize(r#"{"a": 1.0}"#).canonical.as_deref(), Some(r#"{"a":1.0}"#));
    }

    #[test]
    fn test_canonicalize_prose() {
        let c = canonicalize("esto es texto libre sin estructura");
        assert_eq!((c.class, c.status), (Class::Prose, Status::Verified));
        assert!(c.canonical.is_none());
        assert!(c.note.unwrap().contains("prosa no tiene forma canónica"));
    }

    #[test]
    fn test_canonicalize_fenced() {
        let c = canonicalize("```json\n{\"b\": 1, \"a\": 2}\n```");
        assert_eq!((c.class, c.status), (Class::Fenced, Status::Verified));
        let blocks = c.blocks.unwrap();
        assert_eq!(blocks[0].canonical.as_deref(), Some(r#"{"a":2,"b":1}"#));
        assert_eq!(blocks[0].hash.as_deref(), Some("00d22606361e4ed81459d8d02d3ca353c964a6b6e76835d2a5ba505fd3c192f2"));
    }

    #[test]
    fn test_canonicalize_python_is_unsupported() {
        let c = canonicalize("def foo():\n    return 42");
        assert_eq!((c.class, c.status), (Class::Python, Status::Unsupported));
        assert_eq!(c.error.unwrap().code, ERR_PYTHON_AST);
    }

    #[test]
    fn test_canonicalize_empty() {
        let c = canonicalize("");
        assert_eq!(c.status, Status::Rejected);
        assert_eq!(c.error.unwrap().code, "empty");
    }

    /// I1: nunca pánico con entradas extremas.
    #[test]
    fn test_never_panics_on_extreme_inputs() {
        let inputs = [
            String::new(),
            "\u{0}".repeat(1000),
            "```".repeat(100_000),
            "\"\\".repeat(100_000),
            "{\"a\":".repeat(20_000) + "1",
            "[".repeat(100_000),
            "x".repeat(MAX_INPUT_CHARS + 1),
            "\u{2028}\u{85}\x1c".to_string(),
            "😀".repeat(50_000),
        ];
        for text in inputs.iter() {
            let _ = verify(text);
            let _ = canonicalize(text);
        }
    }
}
