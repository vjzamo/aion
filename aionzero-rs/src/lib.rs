//! aionzero-rs — puerto Rust de la capa ZERO de AION (changelog XV).
//!
//! Slice 1: la lógica PURA del contrato que no requiere el núcleo
//! (prototype-rs es un crate binario congelado sin lib target — el acceso
//! al núcleo para hashing/parse/ejecución es un slice futuro pendiente de
//! decisión del promotor):
//!
//! - [`json`]: parser JSON estricto mínimo para payloads de ops.
//! - [`ops`]: puerto fiel de `validate_op`/`_require_ref`/`_validate_c`
//!   (mensajes byte-idénticos a la implementación Python congelada).
//! - [`cum`]: puerto de `_build_cum` (construcción determinista del texto
//!   cumulativo: hoisting de @use/typ/@cap, dedupe, unión ordenada).
//!
//! Verificación diferencial: `tests/goldens.json` (generado DESDE la
//! implementación Python congelada con `tools/gen_goldens.py`) +
//! `tests/differential.rs` (criterios R3/R4/R5, changelog XV).
//!
//! Fuente única de verdad del contrato: `aionzero/` (Python, congelado).
//! Este crate es un puerto verificable, NO una reimplementación libre.

pub const OPS_VERSION: &str = "zero-ops/v1.1";

pub mod canon_json;
pub mod cum;
pub mod intake;
pub mod json;
pub mod ops;
pub mod sha256;