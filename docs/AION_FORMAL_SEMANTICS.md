# AION_FORMAL_SEMANTICS

> M2 (FASE 3) — formalización v0.1. Estado honesto: reglas completas para el núcleo; propiedades enunciadas con esbozos; la prueba mecánica completa queda abierta y las conjeturas están marcadas como tales. Implementación de referencia: `prototype/aioncore/`.

## 1. Sintaxis abstracta

Definida en `prototype/aioncore/ast.py` (fuente única). Módulo: definiciones tipadas + tipos + capacidades + metadatos; cuerpo de definición = término del núcleo:

```
e ::= k | f | s | b | () | x | $n | %n | #h
    | (e₁,…,eₖ) | [e₁,…,eₖ] | f(e₁,…,eₖ) | λ(x₁,…,xₖ).e
    | let x = e₁ in e₂ | if e₁ {e₂} else {e₃}
    | match e₁ {p₁→e₁,…} | op(e₁,e₂) | -e
p ::= k | f | s | b | _ | x | C(p₁,…,pₖ) | (p₁,…,pₖ)
```

## 2. Semántica operacional (small-step sobre configuraciones)

Configuración: `⟨e, σ, ρ, κ, γ⟩` con σ = sustituciones de valores, ρ = entorno (closures), κ = gas restante (presupuesto de pasos), γ = capacidades activas.

Reglas de reducción nucleares (βv, orden de evaluación izquierda-derecha, llamada por valor):

```
(E-Beta)  ⟨(λ(x⃗).e) v⃗, σ, ρ, κ, γ⟩ →⟨e, σ[x⃗↦v⃗], ρ, κ−1, γ⟩        si |x⃗|=|v⃗|
(E-CallF) ⟨g(v⃗), σ, ρ, κ, γ⟩ →⟨e_g, σ[x⃗↦v⃗], ρ, κ−1, γ⟩            g def con cuerpo e_g
(E-Let)   ⟨let x = v in e₂, σ, ρ, κ, γ⟩ →⟨e₂, σ[x↦v], ρ, κ−1, γ⟩
(E-IfT/F) ⟨if true {e₁} else {e₂},…⟩ →⟨e₁,…⟩ ; análoga false
(E-Match) ⟨match C(v⃗) {C(p⃗)→e,…},…⟩ →⟨e, σ[p⃗↦v⃗],…⟩                unificación de patrón
(E-Op)    ⟨op(v₁,v₂),…⟩ →⟨v,…⟩  con trampas: overflow, div0 (AionError)
(E-Gas)   κ=0 ⟹ ⊥_budget  (en tareas agentivas: Err("budget_exceeded"))
(E-Cap)   op con efecto ε∉γ ⟹ ⊥_cap  (AionError capability_denied; nunca capturable)
(E-Host)  builtins std/core: semántica host declarada en builtins.py + AION_PROTOCOL.md
```

No-determinismo solo vía efectos explícitos (`time`, `rand`, `agent`) — ADR-007. `rand(s)` es determinista sobre su semilla (PRNG documentado).

## 3. Sistema de tipos y efectos

Juicio: `Γ, Σ ⊢ e : τ & ε` (Γ: tipos de ligaduras y $n; Σ: constructores/defs/builtins; ε: conjunto de efectos).

Reglas clave (HM con restricción de valor):

```
(T-Pos)   $n : τₙ & {}            si Γ($n)=τₙ
(T-Var)   x : inst(Γ(x)) & {}
(T-Call)  Γ⊢f:(τ⃗→τ'&ε_f)&ε_f ; Γ⊢eᵢ:τᵢ&εᵢ  ⟹  Γ⊢f(e⃗):τ' & ε_f∪ε⃗
(T-Let)   valor Γ⊢e₁:v ⟹ generaliza(ftv(τ₁)∖ftv(Γ)) ; si no, monomórfico
(T-Lam)   Γ,x⃗⊢e:τ&ε ⟹ Γ⊢λx⃗.e:(τ⃗→τ&ε)&{}
(T-Match) Γ⊢e₀:τ₀ ; patróns pᵢ:τ₀ ; ramas eᵢ:τ&εᵢ ⟹ match:τ & ∪εᵢ
(T-Def)   cuerpo : τ_ret & ε_body con ε_body = ε_declarados (igualdad estricta)
```

Unificación estándar (typesys.py). Callbacks de HOFs: tipo `(a→b & {})` — pureza exigida estructuralmente.

## 4. Propiedades y su estado (honestidad obligatoria)

| ID | Propiedad | Enunciado | Estado |
|---|---|---|---|
| **P1** | Seguridad de tipos (progresión+preservación) | Si Γ⊢e:τ y e reduce, entonces reduce a v:τ' con τ'~τ, o trae ⊥ etiquetado (budget/cap/trap) | **Esbozo** (lema de sustitución + casos por regla). Validación empírica: suite 30/30 verde; prueba formal completa pendiente → no se declara demostrada |
| **P2** | Equivalencia canónica T↔B | parse(print(S)) = S y decode(encode(S)) = S para todo S bien formado | **Verificada empíricamente**: E6 fuzzing 100.000 módulos aleatorios, 0 fallos (semilla 20261106, 2026-11-06; ver `experiments/E6/results.json`). Prueba por inducción estructural esbozada; formalización completa pendiente |
| **P3** | Conmutabilidad de deltas | deltas sobre definiciones disjuntas aplican en cualquier orden con igual resultado | **Conjetura** + verificado en caso de prueba; demostración pendiente |
| **P4** | Seguridad de capacidades | Sin γ∋ε no hay reducción E-Host de ε; el análisis estático exige ε_declarados ⊆ @cap | **Argumento de diseño** + test de runtime (capability_denied); la base de aislamiento real (WASM) está pendiente → limitación declarada |
| **P5** | Determinismo por defecto | Programas con ε={} son deterministicos | Consecuencia de E-Host (builtins puros) + PRNG sembrado; no demostrado formalmente |

**Regla del proyecto**: ninguna propiedad pasa a "demostrada" sin prueba mecánica o paper verificable. E6 sustituye a la prueba SOLO como evidencia empírica, y así se etiqueta.
