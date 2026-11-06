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

### P1 — Seguridad de tipos — ✅ DEMOSTRADA MECÁNICAMENTE para el núcleo puro (Lean 4)
**Teorema** (`prototype/formal/CoreSoundness.lean`, Lean 4.35.0): para el **núcleo puro verificado** (enteros con adición total, booleanos, funciones/let/if; De Bruijn; semántica big-step con entornos y closures):

```
soundness : Eval ρ e v → EnvHasTy Γ ρ → HasTy Γ e τ → VHasTy v τ
```

Si un programa bien tipado (con entorno bien tipado) evalúa a un valor, el valor tiene el tipo declarado — forma big-step de progresión+preservación: **un programa bien tipado nunca produce un valor mal tipado**.

`#print axioms soundness` → `[propext]` — sin `sorry`. Construcción: tipado de valores/entornos mutuos (VHasTy/EnvHasTy estilo cons) + lema `envGet` (lookup) + inducción sobre la derivación de evaluación.

**Alcance declarado (honestidad)**: la demostración cubre el núcleo puro; en el lenguaje completo los efectos y trampas (`int_overflow`, `div_by_zero`, `match_failure`, presupuesto, capacidades) son fallos ETIQUETADOS fuera del teorema de tipos — el esbozo estructurado siguiente cubre ese aspecto y la suite de conformance (132 tests) lo valida empíricamente. Ampliar la mecanización a efectos/trampas es trabajo futuro documentado. Para el núcleo con efectos (esbozo): inducción sobre la derivación de tipado con lemas L1 (sustitución respetando la restricción de valor) y L2 (formas canónicas de closures), dominios estrictos de operadores con trampas etiquetadas, y progresión con E-Match como trampa posible (match_failure) mientras la exhaustividad no se verifique.

### P2 — Equivalencia canónica T↔B — evidencia empírica fuerte
**Teorema**: `parse(print(S)) = S` y `decode(encode(S)) = S` para todo S bien formado (restricciones de expresabilidad de T: sin tuplas de 1, sin TVar suelto, floats sin exponente).
**Estado**: E6 fuzzing — **500.000 + 200.000 módulos aleatorios, 0 fallos** (semilla 20261106; revalidado tras ADR-013). Prueba por inducción estructural esbozada (impresor y serializador son homomorfismos estructurales; la no-ambigüedad de T se garantiza por bracket-tipado). Formalización en Lean pendiente; **no se declara demostrado**.

### P3 — Conmutabilidad de deltas — ✅ DEMOSTRADA MECÁNICAMENTE (Lean 4)
**Teorema** (`prototype/formal/DeltaCommutativity.lean`, Lean 4.35.0):
- `upd_comm` — actualizaciones funcionales sobre nombres disjuntos conmutan.
- `replace_rejects` / `replace_accepts` — semántica exacta de la guarda de `from`.
- **`guarded_comm`** — dos ops con nombres disjuntos que triunfan en ambos órdenes producen el MISMO estado final (modelo con guardas de hash y estados como mapas parciales).

`#print axioms guarded_comm` → `[propext, Quot.sound]` — solo los axiomas estándar de Lean; sin `sorry`. Compilar con: `~/.elan/bin/lean prototype/formal/DeltaCommutativity.lean`. La extensión a listas arbitrarias es inducción sobre permutaciones con `swap_adjacent` como paso base (argumento documentado; el paso de par está mecánicamente demostrado). Implementación de referencia verificada además por tests de permutación y fuzzing (2.000 casos).

### P4 — Seguridad de capacidades — argumento de diseño + test
Sin `γ∋ε` no hay reducción E-Host de ε (gate runtime testeado: `capability_denied`); estáticamente, ε_declarados ⊆ @cap se exige con igualdad estricta por definición. Base de aislamiento real (WASM) pendiente → la garantía de v0.1 es de **control de acceso lógico**, no de aislamiento de memoria.

### P5 — Determinismo por defecto — consecuencia constructiva
Los builtins puros son funciones totales del host sin fuentes de no-determinismo; `rand(s)` es PRNG determinista sobre semilla; el tiempo solo entra por efecto `time`. Verificación formal pendiente.

**Regla del proyecto**: ninguna propiedad pasa a "demostrada" sin prueba mecánica o revisión verificable. E6/tests sustituyen a la prueba SOLO como evidencia empírica, y así se etiqueta.
