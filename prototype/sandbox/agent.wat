;; AION — Sandbox WASM (slice de ADR-003; pre-registro changelog XI, 2026-12-09)
;;
;; Guest `agent`: efecto `agent_eval` (delegación con presupuesto) tras una
;; ABI DECLARADA y gateada por capacidades. El único camino hacia la
;; delegación del host es el import `aion.host.eval`; host.py lo define
;; SOLO si `agent` ∈ caps → si no, la instantación se rechaza (denegación
;; estructural → AionError("capability_denied")). Mismo patrón que now.wat.
;;
;; ABI del canal (desviaciones declaradas en changelog XI):
;;   delegate(name_ptr, name_len, args_ptr, nargs, budget)
;;     -> (status i32, payload i64)
;;   status : 0=Ok · 1=budget_exceeded · 2=trap:<code> · 3=error duro
;;   payload: valor i64 si Ok; 0 si no.
;;   Los strings de error NO cruzan la frontera (la fidelidad completa de
;;   Res(I64,STR) se conserva del lado host en el vadt devuelto).
;; Layout de memoria (lo escribe el host antes de la llamada):
;;   nombre UTF-8 en offset 0 (≤256 B); args i64 LE en offset 512 (≤32).
;;
;; Compilar: wat2wasm -o agent.wasm agent.wat
(module
  ;; typeuse del import sin nombres de param/result (wat2wasm los rechaza
  ;; en el tipo del import); el id $host_eval sí se permite.
  (import "aion.host" "eval"
    (func $host_eval (param i32 i32 i32 i32 i64) (result i32) (result i64)))
  (memory (export "memory") 1)
  (func (export "delegate")
    (param $name_ptr i32) (param $name_len i32)
    (param $args_ptr i32) (param $nargs i32)
    (param $budget i64)
    (result i32) (result i64)
    local.get $name_ptr
    local.get $name_len
    local.get $args_ptr
    local.get $nargs
    local.get $budget
    call $host_eval))