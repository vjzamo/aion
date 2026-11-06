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

### P1 — Seguridad de tipos (progresión + preservación) — esbozo estructurado
**Teorema** (para el núcleo sin efectos; efectos → trampas etiquetadas): si `∅ ⊢ e : τ` y `κ>0`, entonces o bien `e` es un valor, o bien existe `e'` con `⟨e,σ,ρ,κ,γ⟩ → ⟨e',…⟩` y `∅ ⊢ e' : τ'` con `τ' = τ` tras normalización (preservación), y nunca se atasca salvo reglas E-Gas/E-Cap/E-Host-trap (progresión).

**Esbozo** (inducción sobre la derivación de tipado):
- *Lemas auxiliares*: (L1) sustitución: si `Γ,x:τ ⊢ e : τ'` y `⊢ v : τ` entonces `Γ ⊢ e[v/x] : τ'` — por inducción en e, usando que la generalización de `let` respeta la restricción de valor (los cuantificados solo aparecen en tipos de valores, que no capturan). (L2) formas canónicas: si `⊢ v : TFun(τ⃗→τ)` entonces v es cierre o def-ref con aridad |τ⃗|.
- *Preservación*: casos por regla — T-Int/…: valores, trivial; T-Call: por L1+L2 con comprobación de aridad hecha en el tipado (arity_mismatch es estático); T-Let: restricción de valor garantiza que generalizar no captura variables del entorno (ftv(env) excluido); T-Match: el patrón bien tipado contra τ₀ garantiza bindings bien tipados (lema de patrones); T-Bin: dominios estrictos (i64/i64, bool/bool) con trampas de dominio etiquetadas (int_overflow, div_by_zero) — fuera del teorema de tipos, dentro de "seguridad" (sin comportamiento indefinido).
- *Progresión*: casos por sintaxis — cada forma no-valor con κ>0 tiene regla aplicable; E-Match puede fallar (match_failure) → **trampa etiquetada**, no atasco silencioso; la exhaustividad de match no está verificada en v0.1 (limitación declarada).
**Estado**: esbozo estructurado completo sobre el núcleo; NO verificado mecánicamente (Lean/Coq pendiente). Validación empírica: suite 95/95. **No se declara demostrado.**

### P2 — Equivalencia canónica T↔B — evidencia empírica fuerte
**Teorema**: `parse(print(S)) = S` y `decode(encode(S)) = S` para todo S bien formado (restricciones de expresabilidad de T: sin tuplas de 1, sin TVar suelto, floats sin exponente).
**Estado**: E6 fuzzing — **500.000 módulos aleatorios, 0 fallos** (semilla 20261106). Prueba por inducción estructural esbozada (impresor y serializador son homomorfismos estructurales; la no-ambigüedad de T se garantiza por bracket-tipado). Formalización pendiente; **no se declara demostrado**.

### P3 — Conmutabilidad de deltas — argumento inductivo + propiedad testeada
**Teorema**: sea Δ un conjunto de deltas v0.2 con a lo sumo una operación por nombre de definición; entonces cualquier orden de aplicación produce el mismo módulo (o el mismo fallo de verificación).
**Argumento**: las ops v0.2 (add/replace/deprecate) son funciones parciales sobre el *nombre*, con guardas por hash (`from`) y reconstrucción verificada por hash (`to`); dos ops con nombres distintos modifican entradas disjuntas del mapa nombre→def, y la normalización canónica ordena el resultado ⇒ conmutatividad por conmutatividad de actualizaciones disjuntas de mapa. Los edits de subárbol son internos a una op ⇒ no afectan.
**Estado**: argumento aceptado como prueba informal razonada; **verificación empírica**: test de permutaciones (`test_delta_commutativity`) + fuzzing de edits 2.000 casos con verificación de hash en cada reconstrucción. Prueba mecánica pendiente. **No se declara demostrado formalmente.**

### P4 — Seguridad de capacidades — argumento de diseño + test
Sin `γ∋ε` no hay reducción E-Host de ε (gate runtime testeado: `capability_denied`); estáticamente, ε_declarados ⊆ @cap se exige con igualdad estricta por definición. Base de aislamiento real (WASM) pendiente → la garantía de v0.1 es de **control de acceso lógico**, no de aislamiento de memoria.

### P5 — Determinismo por defecto — consecuencia constructiva
Los builtins puros son funciones totales del host sin fuentes de no-determinismo; `rand(s)` es PRNG determinista sobre semilla; el tiempo solo entra por efecto `time`. Verificación formal pendiente.

**Regla del proyecto**: ninguna propiedad pasa a "demostrada" sin prueba mecánica o revisión verificable. E6/tests sustituyen a la prueba SOLO como evidencia empírica, y así se etiqueta.
