;; AION — Sandbox WASM (slice de ADR-003; pre-registro changelog X, 2026-12-09)
;;
;; Guest `rand`: PRNG determinista de aioncore.builtins._rand (LCG),
;; cómputo PURO — superficie de imports VACÍA. Consecuencia de aislamiento
;; (criterio A3): este guest no puede alcanzar por construcción ninguna
;; función del host (time/agent/otras): la sección de imports no existe.
;;
;; Semántica exacta de _rand (Python, enteros arbitrarios + máscara):
;;   (seed * 6364136223846793005 + 1442695040888963407) & (2**63 - 1)
;; en i64: i64.mul/i64.add hacen wrap mod 2^64 (exactamente la semántica
;; de Python antes de la máscara) y i64.and con 2^63-1 deja el mismo
;; resultado no-negativo para semillas negativas (complemento a dos).
;; Equivalencia verificada en tests/test_sandbox_wasm.py (criterio A2,
;; ≥1000 semillas incl. extremos i64).
;;
;; Compilar: wat2wasm -o rand.wasm rand.wat   (WABT del sistema)
;; Host:     host.py (wasmtime, venv externo ~/.cache/aion-sandbox)
(module
  (func (export "rand") (param $seed i64) (result i64)
    local.get $seed
    i64.const 6364136223846793005
    i64.mul
    i64.const 1442695040888963407
    i64.add
    i64.const 9223372036854775807
    i64.and))