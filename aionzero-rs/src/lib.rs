//! aionzero-rs — puerto Rust de la capa ZERO de AION (changelog XV).
//!
//! La fuente única de verdad del contrato es `aionzero/` (Python, congelado).
//! Este crate es un puerto verificable, NO una reimplementación libre: cada
//! módulo se comprueba contra goldens generados DESDE Python.
//!
//! - [`json`]: parser JSON —estricto para ops, gramática de `json.loads` para
//!   clasificar— con límite de anidación y errores tipados.
//! - [`ops`]: puerto fiel de `validate_op`/`_require_ref`/`_validate_c`
//!   (mensajes byte-idénticos a la implementación Python).
//! - [`cum`]: puerto de `_build_cum` (texto cumulativo determinista).
//! - [`sha256`]: SHA-256 propio (FIPS 180-4), para build offline (criterio R1).
//! - [`canon_json`]: JSON canónico fiel a `json.dumps(sort_keys, compacto,
//!   ensure_ascii=False)`, incluido el formato de flotantes de `repr()`.
//! - [`intake`]: clasificación, guardas y rechazos de `intake.py`. Identidad
//!   cross-impl verificada para `prose`, `json` y vallas de bloques soportados;
//!   lo que el puerto no puede certificar sale como `Unsupported`, sin hash.
//!
//! Verificación diferencial (dos baterías de goldens, nunca editadas a mano):
//! - `tests/goldens.json` ← `tools/gen_goldens.py` (ops + cumulativo; R3/R4/R5).
//! - `tests/goldens_intake.json` ← `tools/gen_intake_goldens.py` (intake: 571
//!   casos entre corpus real E5, frontera y aleatorio; fuzz de flotantes y de
//!   canonicalización JSON).
//!
//! Fuera de alcance del puerto (divulgado): hash y canonicalización de las
//! clases `python` y `aion` (requieren el AST de Python y el núcleo
//! CONGELADO), el replay de sobres ops (requiere `HashStore`) y los enteros
//! JSON fuera de rango i64. `prototype-rs` es un crate binario congelado sin
//! lib target: el acceso al núcleo sigue pendiente de decisión.

pub const OPS_VERSION: &str = "zero-ops/v1.1";

pub mod canon_json;
pub mod cum;
pub mod intake;
pub mod json;
pub mod ops;
pub mod sha256;
