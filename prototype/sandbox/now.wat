;; AION — Sandbox WASM (slice de ADR-003; pre-registro changelog X, 2026-12-09)
;;
;; Guest `now`: efecto `time` tras una ABI DECLARADA y gateada por
;; capacidades (ADR-001). El único camino hacia el host es el import
;; `aion.host.now`; el host (host.py) lo define SOLO si la capacidad
;; `time` está declarada en caps. Si no lo está, el import no existe en
;; la ABI → la instantación se rechaza (WasmtimeError "unknown import")
;; y el host lo mapea a AionError("capability_denied"): la denegación es
;; AUSENCIA ESTRUCTURAL de la función, no una comprobación en runtime.
;;
;; Compilar: wat2wasm -o now.wasm now.wat
(module
  (import "aion.host" "now" (func $host_now (result i64)))
  (func (export "now") (result i64)
    call $host_now))