/-!
# P2 (capa B) — Equivalencia canónica decode(encode(S)) = S — mecanización a nivel de modelo

Extensión de FASE 3 / M2 (reposicionamiento ADR-015: activos verificados).
Mecanización de la mitad B de la propiedad P2
(`docs/AION_FORMAL_SEMANTICS.md`) a nivel de modelo de datos, con alcance
declarado (disciplina P1/P3: el alcance se declara antes de los resultados).

## Alcance IN (lo que se prueba aquí)

- Modelo inductivo de `Term`/`Ty`/`Pat` fiel a `prototype/aioncore/ast.py`.
- Codificación estructural fiel a `prototype/aioncore/serial.py`:
  tags de término 0–16, de patrón 0–7, de tipo 0–9.
- CBOR a nivel de modelo de datos (`cbOfB`/`bOfCB`: int/texto/bool/array +
  payload flotante opaco).
- Teoremas de ida-y-vuelta:
  * `bToTerm (termToB t) = some t` — incondicional, para cualquier payload `P`.
  * `bToPat (patToB p) = some p` — incondicional, para cualquier payload `P`.
  * `bToType (typeToB t) = some t` — bajo hipótesis `NoTVars P t` y
    `CanonEffs P t` (efectos estrictamente crecientes; la implementación
    guarda `sorted(effs)` y decodifica `frozenset`: bajo `Canon`, ordenar es
    identidad y la ida-y-vuelta es exacta a nivel de lista).
  * Composiciones a través del modelo CBOR (`termRTcb`, `patRTcb`,
    `typeRTcb`).

## Alcance OUT (declarado — no se afirma más)

- Capa T a nivel de string (impresor/parser sobre strings: `repr` de floats
  Python, precedencia de operadores, lexing) → permanece evidencia empírica
  E6 (700k PASS) + argumento estructural.
- Ruta TVar del renombrado canónico ADR-013 (`TVar "x" → "a"`): excluida por
  la hipótesis `NoTVars` del teorema de tipos (el hilado `ren` de
  `serial.py` es inert bajo `NoTVars`); el modelo almacena el nombre TVar
  tal cual. Cubierta por argumento estructural (ADR-013) + E6 (200k
  post-ADR-013).
- Fidelidad IEEE754: el payload `P` es opaco; los teoremas valen para
  CUALQUIER payload.
- Fidelidad byte-level de CBOR (varints, major types) → cubierta por tests
  de `prototype/aioncore/cbor.py` + E6 end-to-end.
- Canonicalización de orden de `module_to_b` (sorts por nombre).
- Normalización `sorted(effs)`/`frozenset` (el modelo usa `List String`
  bajo la hipótesis `Canon`).

## Desviaciones declaradas

- Los decodificadores del modelo devuelven `none` en formas malformadas
  donde la implementación lanza `ValueError`/`IndexError` (fiel en contenido;
  más estrictos en forma: la implementación indexa posicionalmente sin
  verificar formas, el modelo casea las formas exactas que el codificador
  siempre produce).
- La codificación de tipos del modelo no hilaba el mapa `ren` de ADR-013
  (enmienda del 2026-12-09 en `AION_CHANGELOG.md` sección IX: inert bajo
  `NoTVars`; transportarlo habría añadido inducciones de invarianza sin
  valor probatorio).

## Mecanismo y verificación

`~/.elan/bin/lean prototype/formal/BRoundTrip.lean` — compila sin `sorry`.
Recursión bienfundada (`mutual` + `termination_by` + `decreasing_by`) para
los decodificadores (encadenamiento `Option`); recursión estructural/`map`
para codificadores. `partial def` descartado: contamina `#print axioms` con
`sorryAx` (probeado 2026-12-09, ver changelog sección IX).
-/

-- ============================================================================
-- Suma de listas de Nat (propia, sin dependencia de core)
-- ============================================================================

def lsum : List Nat → Nat
  | [] => 0
  | a :: as => a + lsum as

-- ============================================================================
-- Modelo inductivo (fiel a `ast.py`)
-- ============================================================================

/-- Patrones — refleja `ast.py` (`PInt..PTuple`; tags 0–7 de `serial.py`). -/
inductive Pat (P : Type) where
  | pint (v : Int)
  | pfloat (v : P)
  | pstr (v : String)
  | pbool (v : Bool)
  | pwild
  | pvar (name : String)
  | pconstr (name : String) (pats : List (Pat P))
  | ptuple (pats : List (Pat P))

/-- Términos — refleja `ast.py` (`EInt..EHash`; tags 0–16 de `serial.py`). -/
inductive Term (P : Type) where
  | eint (v : Int)
  | efloat (v : P)
  | estr (v : String)
  | ebool (v : Bool)
  | eunit
  | evar (name : String)
  | etuple (items : List (Term P))
  | elist (items : List (Term P))
  | ecall (fn : Term P) (args : List (Term P))
  | elambda (params : List String) (body : Term P)
  | elet (name : String) (init : Term P) (body : Term P)
  | eif (c : Term P) (t : Term P) (e : Term P)
  | ematch (scrut : Term P) (cases : List (Pat P × Term P))
  | ebin (op : String) (l : Term P) (r : Term P)
  | eun (op : String) (e : Term P)
  | epos (n : Int)
  | ehash (h : String)

/-- Tipos — refleja `ast.py` (`I64..TFun`; tags 0–9 de `serial.py`). -/
inductive Ty (P : Type) where
  | i64 | f64 | bool | str | unit
  | tvar (name : String)
  | tlist (elem : Ty P)
  | ttuple (items : List (Ty P))
  | tadt (name : String) (args : List (Ty P))
  | tfun (params : List (Ty P)) (ret : Ty P) (effs : List String)

/-- Estructura B — refleja `serial.py`: listas anidadas `[tag, payload...]`
con transporte CBOR (nivel de modelo de datos). -/
inductive BVal (P : Type) where
  | bint (v : Int)
  | bfloat (v : P)
  | bstr (v : String)
  | bbool (v : Bool)
  | barr (items : List (BVal P))

/-- CBOR a nivel de modelo de datos (subconjunto canónico usado en B). La
fidelidad byte-level (varints, major types) está fuera de alcance: cubierta
por tests de `cbor.py` + E6. -/
inductive CB (P : Type) where
  | cint (v : Int)
  | cfloat (v : P)
  | ctext (v : String)
  | cbool (v : Bool)
  | cnil
  | carray (items : List (CB P))

-- ============================================================================
-- Medidas (terminación de la recursión bienfundada y pruebas acotadas)
-- ============================================================================

/-- Tamaño estructural de una B-val (número de nodos). -/
def cSize {P : Type} : BVal P → Nat
  | .bint _ | .bfloat _ | .bstr _ | .bbool _ => 1
  | .barr xs => 1 + lsum (xs.map cSize)

theorem cSize_pos {P : Type} (b : BVal P) : 1 ≤ cSize b := by
  cases b <;> simp [cSize]

/-- Tamaño estructural de patrones (medida de `patToB` y de la inducción
acotada `patRT_aux`). -/
def pSize {P : Type} : Pat P → Nat
  | .pint _ | .pfloat _ | .pstr _ | .pbool _ | .pwild | .pvar _ => 1
  | .pconstr _ ps => 1 + lsum (ps.map pSize)
  | .ptuple ps => 1 + lsum (ps.map pSize)

mutual
/-- Tamaño estructural de términos (medida de la inducción acotada
`termRT_aux`). El caso `ematch` delega en `tSizeArm`: el verificador de
terminación rechaza la proyección `a.2` bajo `map` (probeado 2026-12-09). -/
def tSize {P : Type} : Term P → Nat
  | .eint _ | .efloat _ | .estr _ | .ebool _ | .eunit | .evar _ | .epos _
    | .ehash _ => 1
  | .etuple ts => 1 + lsum (ts.map tSize)
  | .elist ts => 1 + lsum (ts.map tSize)
  | .ecall f args => 1 + tSize f + lsum (args.map tSize)
  | .elambda _ b => 1 + tSize b
  | .elet _ i b => 1 + tSize i + tSize b
  | .eif c t e => 1 + tSize c + tSize t + tSize e
  | .ematch s cs => 1 + tSize s + tSizeArm cs
  | .ebin _ l r => 1 + tSize l + tSize r
  | .eun _ e => 1 + tSize e

/-- Tamaño de la lista de brazos de un `match` (recursión estructural
directa sobre la lista; evita la proyección bajo `map`). -/
def tSizeArm {P : Type} : List (Pat P × Term P) → Nat
  | [] => 0
  | (p, t) :: rest => pSize p + tSize t + tSizeArm rest
end

/-- `tSizeArm` es la suma de las contribuciones por brazo: conecta la medida
con la hipótesis puntual de `bToArmListRT` en la prueba de `termRT_aux`. -/
theorem tSizeArm_eq {P : Type} (cs : List (Pat P × Term P)) :
    tSizeArm cs = lsum (cs.map fun a => pSize a.1 + tSize a.2) := by
  induction cs with
  | nil => simp [tSizeArm, lsum]
  | cons y ys ih =>
      cases y with
      | mk p t => simp [tSizeArm, lsum, ih]

/-- Tamaño estructural de tipos (medida de la inducción acotada `typeRT_aux`). -/
def ySize {P : Type} : Ty P → Nat
  | .i64 | .f64 | .bool | .str | .unit | .tvar _ => 1
  | .tlist e => 1 + ySize e
  | .ttuple ts => 1 + lsum (ts.map ySize)
  | .tadt _ args => 1 + lsum (args.map ySize)
  | .tfun ps r _ => 1 + lsum (ps.map ySize) + ySize r

theorem ySize_pos {P : Type} (t : Ty P) : 1 ≤ ySize t := by
  cases t <;> simp [ySize] <;> omega

/-- Tamaño de un CBOR de modelo de datos (medida de `bOfCB`). -/
def cBSize {P : Type} : CB P → Nat
  | .cint _ | .cfloat _ | .ctext _ | .cbool _ | .cnil => 1
  | .carray xs => 2 + lsum (xs.map cBSize)

theorem cBSize_pos {P : Type} (c : CB P) : 1 ≤ cBSize c := by
  cases c <;> simp [cBSize] <;> omega

-- ============================================================================
-- Codificadores estructurales (fiel a `serial.py`)
-- ============================================================================

/-- `pat_to_b`: tags 0–7. La ruta de subpatrones usa `map` (recursión
estructural oculta a `List.map`, aceptada por el checker sin WF). -/
def patToB {P : Type} : Pat P → BVal P
  | .pint v => .barr [.bint 0, .bint v]
  | .pfloat v => .barr [.bint 1, .bfloat v]
  | .pstr s => .barr [.bint 2, .bstr s]
  | .pbool b => .barr [.bint 3, .bbool b]
  | .pwild => .barr [.bint 4]
  | .pvar n => .barr [.bint 5, .bstr n]
  | .pconstr n ps => .barr [.bint 6, .bstr n, .barr (ps.map patToB)]
  | .ptuple ps => .barr [.bint 7, .barr (ps.map patToB)]

mutual
/-- `term_to_b`: tags 0–16. El caso `ematch` delega en `encArmList` (mismo
motivo de terminación que `tSizeArm`). -/
def termToB {P : Type} : Term P → BVal P
  | .eint v => .barr [.bint 0, .bint v]
  | .efloat v => .barr [.bint 1, .bfloat v]
  | .estr s => .barr [.bint 2, .bstr s]
  | .ebool b => .barr [.bint 3, .bbool b]
  | .eunit => .barr [.bint 4]
  | .evar n => .barr [.bint 5, .bstr n]
  | .etuple ts => .barr [.bint 6, .barr (ts.map termToB)]
  | .elist ts => .barr [.bint 7, .barr (ts.map termToB)]
  | .ecall f args => .barr [.bint 8, termToB f, .barr (args.map termToB)]
  | .elambda ps body =>
      .barr [.bint 9, .barr (ps.map (fun s => BVal.bstr s)), termToB body]
  | .elet n i b => .barr [.bint 10, .bstr n, termToB i, termToB b]
  | .eif c t e => .barr [.bint 11, termToB c, termToB t, termToB e]
  | .ematch s cs =>
      .barr [.bint 12, termToB s, .barr (encArmList cs)]
  | .ebin op l r => .barr [.bint 13, .bstr op, termToB l, termToB r]
  | .eun op e => .barr [.bint 14, .bstr op, termToB e]
  | .epos n => .barr [.bint 15, .bint n]
  | .ehash h => .barr [.bint 16, .bstr h]

/-- Codificación de los brazos de un `match`: `[[patB, termB], ...]` (fiel a
`serial.py`); recursión estructural directa sobre la lista. -/
def encArmList {P : Type} : List (Pat P × Term P) → List (BVal P)
  | [] => []
  | (p, t) :: rest => .barr [patToB p, termToB t] :: encArmList rest
end

/-- `encArmList` coincide con la codificación por `map` de los brazos (forma
en que la enuncia `bToArmListRT`). -/
theorem encArmList_eq {P : Type} (cs : List (Pat P × Term P)) :
    encArmList cs = cs.map (fun a => BVal.barr [patToB a.1, termToB a.2]) := by
  induction cs with
  | nil => simp [encArmList]
  | cons y ys ih =>
      cases y with
      | mk p t => simp [encArmList, ih]

/-- `type_to_b`: tags 0–9. La rama TVar almacena el nombre tal cual (el
renombrado ADR-013 está fuera del alcance mecanizado: excluido por
`NoTVars`, ver cabecera). -/
def typeToB {P : Type} : Ty P → BVal P
  | .i64 => .barr [.bint 0]
  | .f64 => .barr [.bint 1]
  | .bool => .barr [.bint 2]
  | .str => .barr [.bint 3]
  | .unit => .barr [.bint 4]
  | .tvar n => .barr [.bint 5, .bstr n]
  | .tlist e => .barr [.bint 6, typeToB e]
  | .ttuple items => .barr [.bint 7, .barr (items.map typeToB)]
  | .tadt n args => .barr [.bint 8, .bstr n, .barr (args.map typeToB)]
  | .tfun params ret effs =>
      .barr
        [.bint 9, .barr (params.map typeToB), typeToB ret,
         .barr (effs.map (fun s => BVal.bstr s))]

/-- `cbor.encode` a nivel de modelo de datos (subconjunto canónico de B:
int/texto/bool/array; el payload flotante viaja opaco). -/
def cbOfB {P : Type} : BVal P → CB P
  | .bint v => .cint v
  | .bfloat v => .cfloat v
  | .bstr s => .ctext s
  | .bbool b => .cbool b
  | .barr xs => .carray (xs.map cbOfB)

-- ============================================================================
-- Decodificadores: helpers standalone y bloque mutual bienfundado
-- ============================================================================

/-- Extrae un nombre/cadena de un payload B (la implementación indexa sin
verificar; el modelo casea la forma exacta que el codificador produce). -/
def bToName {P : Type} : BVal P → Option String
  | .bstr s => some s
  | _ => none

/-- Decodifica una lista de cadenas B (parámetros de lambda, efectos).
Recursión estructural sobre la lista. -/
def bToStrList {P : Type} : List (BVal P) → Option (List String)
  | [] => some []
  | x :: xs =>
      match bToName x with
      | some s =>
          match bToStrList xs with
          | some ss => some (s :: ss)
          | none => none
      | none => none

/-! ### Decodificadores principales (recursión bienfundada)

Medidas: `cSize b` para decodificadores de valor; `lsum (xs.map cSize) + 1`
para los de lista (el `+1` da el slack necesario para que cada llamada
decrezca estrictamente). Cada forma malformada → `none` (la implementación
lanza `ValueError`). -/

mutual
/-- `b_to_term`: tags 0–16. -/
def bToTerm {P : Type} (b : BVal P) : Option (Term P) :=
  match b with
  | .barr [.bint 0, .bint v] => some (.eint v)
  | .barr [.bint 1, .bfloat v] => some (.efloat v)
  | .barr [.bint 2, .bstr s] => some (.estr s)
  | .barr [.bint 3, .bbool vb] => some (.ebool vb)
  | .barr [.bint 4] => some .eunit
  | .barr [.bint 5, .bstr n] => some (.evar n)
  | .barr [.bint 6, .barr ts] =>
      match bToTermList ts with
      | some xs => some (.etuple xs)
      | none => none
  | .barr [.bint 7, .barr ts] =>
      match bToTermList ts with
      | some xs => some (.elist xs)
      | none => none
  | .barr [.bint 8, fb, .barr args] =>
      match bToTerm fb with
      | some f =>
          match bToTermList args with
          | some as => some (.ecall f as)
          | none => none
      | none => none
  | .barr [.bint 9, .barr ps, body] =>
      match bToStrList ps with
      | some xs =>
          match bToTerm body with
          | some bd => some (.elambda xs bd)
          | none => none
      | none => none
  | .barr [.bint 10, nb, ib, bb] =>
      match bToName nb with
      | some n =>
          match bToTerm ib with
          | some i =>
              match bToTerm bb with
              | some bd => some (.elet n i bd)
              | none => none
          | none => none
      | none => none
  | .barr [.bint 11, cb, tb, eb] =>
      match bToTerm cb with
      | some c =>
          match bToTerm tb with
          | some t =>
              match bToTerm eb with
              | some e => some (.eif c t e)
              | none => none
          | none => none
      | none => none
  | .barr [.bint 12, sb, .barr arms] =>
      match bToTerm sb with
      | some s =>
          match bToArmList arms with
          | some cs => some (.ematch s cs)
          | none => none
      | none => none
  | .barr [.bint 13, ob, lb, rb] =>
      match bToName ob with
      | some op =>
          match bToTerm lb with
          | some l =>
              match bToTerm rb with
              | some r => some (.ebin op l r)
              | none => none
          | none => none
      | none => none
  | .barr [.bint 14, ob, eb] =>
      match bToName ob with
      | some op =>
          match bToTerm eb with
          | some e => some (.eun op e)
          | none => none
      | none => none
  | .barr [.bint 15, .bint n] => some (.epos n)
  | .barr [.bint 16, .bstr h] => some (.ehash h)
  | _ => none
termination_by cSize b
decreasing_by
  all_goals simp [cSize, lsum]
  all_goals omega

/-- Decodifica la lista de payloads de un término (etuplas/listas/args). -/
def bToTermList {P : Type} (xs : List (BVal P)) : Option (List (Term P)) :=
  match xs with
  | [] => some []
  | x :: rest =>
      match bToTerm x with
      | some t =>
          match bToTermList rest with
          | some ts => some (t :: ts)
          | none => none
      | none => none
termination_by lsum (xs.map cSize) + 1
decreasing_by
  all_goals simp [lsum]
  all_goals (first | omega | (have := cSize_pos x; omega))

/-- `b_to_pat`: tags 0–7. -/
def bToPat {P : Type} (b : BVal P) : Option (Pat P) :=
  match b with
  | .barr [.bint 0, .bint v] => some (.pint v)
  | .barr [.bint 1, .bfloat v] => some (.pfloat v)
  | .barr [.bint 2, .bstr s] => some (.pstr s)
  | .barr [.bint 3, .bbool vb] => some (.pbool vb)
  | .barr [.bint 4] => some .pwild
  | .barr [.bint 5, .bstr n] => some (.pvar n)
  | .barr [.bint 6, .bstr n, .barr ps] =>
      match bToPatList ps with
      | some xs => some (.pconstr n xs)
      | none => none
  | .barr [.bint 7, .barr ps] =>
      match bToPatList ps with
      | some xs => some (.ptuple xs)
      | none => none
  | _ => none
termination_by cSize b
decreasing_by
  all_goals simp [cSize, lsum]
  all_goals omega

/-- Decodifica la lista de subpatrones. -/
def bToPatList {P : Type} (xs : List (BVal P)) : Option (List (Pat P)) :=
  match xs with
  | [] => some []
  | x :: rest =>
      match bToPat x with
      | some p =>
          match bToPatList rest with
          | some ps => some (p :: ps)
          | none => none
      | none => none
termination_by lsum (xs.map cSize) + 1
decreasing_by
  all_goals simp [lsum]
  all_goals (first | omega | (have := cSize_pos x; omega))

/-- Decodifica la lista de brazos de un `match`: cada brazo es
`[patB, termB]` (fiel a `serial.py`). -/
def bToArmList {P : Type} (xs : List (BVal P))
    : Option (List (Pat P × Term P)) :=
  match xs with
  | [] => some []
  | x :: rest =>
      match x with
      | .barr [pb, tb] =>
          match bToPat pb with
          | some p =>
              match bToTerm tb with
              | some t =>
                  match bToArmList rest with
                  | some cs => some ((p, t) :: cs)
                  | none => none
              | none => none
          | none => none
      | _ => none
termination_by lsum (xs.map cSize) + 1
decreasing_by
  all_goals simp [cSize, lsum]
  all_goals (first | omega | (have := cSize_pos x; omega))

/-- `b_to_type`: tags 0–9. -/
def bToType {P : Type} (b : BVal P) : Option (Ty P) :=
  match b with
  | .barr [.bint 0] => some .i64
  | .barr [.bint 1] => some .f64
  | .barr [.bint 2] => some .bool
  | .barr [.bint 3] => some .str
  | .barr [.bint 4] => some .unit
  | .barr [.bint 5, .bstr n] => some (.tvar n)
  | .barr [.bint 6, eb] =>
      match bToType eb with
      | some e => some (.tlist e)
      | none => none
  | .barr [.bint 7, .barr bs] =>
      match bToTypeList bs with
      | some xs => some (.ttuple xs)
      | none => none
  | .barr [.bint 8, .bstr n, .barr bs] =>
      match bToTypeList bs with
      | some xs => some (.tadt n xs)
      | none => none
  | .barr [.bint 9, .barr ps, ret, .barr es] =>
      match bToTypeList ps with
      | some xs =>
          match bToType ret with
          | some r =>
              match bToStrList es with
              | some effs => some (.tfun xs r effs)
              | none => none
          | none => none
      | none => none
  | _ => none
termination_by cSize b
decreasing_by
  all_goals simp [cSize, lsum]
  all_goals omega

/-- Decodifica la lista de subtipos. -/
def bToTypeList {P : Type} (xs : List (BVal P)) : Option (List (Ty P)) :=
  match xs with
  | [] => some []
  | x :: rest =>
      match bToType x with
      | some t =>
          match bToTypeList rest with
          | some ts => some (t :: ts)
          | none => none
      | none => none
termination_by lsum (xs.map cSize) + 1
decreasing_by
  all_goals simp [lsum]
  all_goals (first | omega | (have := cSize_pos x; omega))
end

/-! ### Decodificador CBOR (modelo de datos) -/

mutual
/-- `cbor.decode` a nivel de modelo de datos. -/
def bOfCB {P : Type} (c : CB P) : Option (BVal P) :=
  match c with
  | .cint v => some (.bint v)
  | .cfloat v => some (.bfloat v)
  | .ctext s => some (.bstr s)
  | .cbool b => some (.bbool b)
  | .cnil => none
  | .carray xs =>
      match bOfCBList xs with
      | some bs => some (.barr bs)
      | none => none
termination_by cBSize c
decreasing_by
  all_goals simp [cBSize]
  all_goals omega

/-- Decodifica una lista de CBORs. -/
def bOfCBList {P : Type} (xs : List (CB P)) : Option (List (BVal P)) :=
  match xs with
  | [] => some []
  | x :: rest =>
      match bOfCB x with
      | some b =>
          match bOfCBList rest with
          | some bs => some (b :: bs)
          | none => none
      | none => none
termination_by lsum (xs.map cBSize) + 1
decreasing_by
  all_goals simp [lsum]
  all_goals (first | omega | (have := cBSize_pos x; omega))
end

-- ============================================================================
-- Hipótesis del teorema de tipos (predicados inductivos: la inversión es
-- `cases` directo; `∀ x ∈ ts, _` bajo constructor evita recursión WF)
-- ============================================================================

/-- Tipos sin variables de tipo libres. La ruta TVar queda fuera del
alcance mecanizado (ver cabecera): no hay constructor para `.tvar`, así que
`NoTVars P (.tvar _)` es inhabitado y `cases` lo cierra. -/
inductive NoTVars (P : Type) : Ty P → Prop where
  | i64 : NoTVars P Ty.i64
  | f64 : NoTVars P Ty.f64
  | bool : NoTVars P Ty.bool
  | str : NoTVars P Ty.str
  | unit : NoTVars P Ty.unit
  | tlist (e : Ty P) : NoTVars P e → NoTVars P (Ty.tlist e)
  | ttuple (ts : List (Ty P)) :
      (∀ x ∈ ts, NoTVars P x) → NoTVars P (Ty.ttuple ts)
  | tadt (n : String) (args : List (Ty P)) :
      (∀ x ∈ args, NoTVars P x) → NoTVars P (Ty.tadt n args)
  | tfun (ps : List (Ty P)) (r : Ty P) (es : List String) :
      (∀ x ∈ ps, NoTVars P x) → NoTVars P r → NoTVars P (Ty.tfun ps r es)

/-- Lista de efectos canónica: estrictamente creciente (luego sin
duplicados). La implementación guarda `sorted(effs)` y decodifica
`frozenset`: bajo `Canon`, ordenar es identidad y la ida-y-vuelta es exacta
a nivel de lista. -/
inductive Canon : List String → Prop where
  | nil : Canon []
  | single (s : String) : Canon [s]
  | step {a b : String} {t : List String} :
      a < b → Canon (b :: t) → Canon (a :: b :: t)

/-- Efectos canónicos en todos los subtipos de una función. -/
inductive CanonEffs (P : Type) : Ty P → Prop where
  | i64 : CanonEffs P Ty.i64
  | f64 : CanonEffs P Ty.f64
  | bool : CanonEffs P Ty.bool
  | str : CanonEffs P Ty.str
  | unit : CanonEffs P Ty.unit
  | tvar (n : String) : CanonEffs P (Ty.tvar n)
  | tlist (e : Ty P) : CanonEffs P e → CanonEffs P (Ty.tlist e)
  | ttuple (ts : List (Ty P)) :
      (∀ x ∈ ts, CanonEffs P x) → CanonEffs P (Ty.ttuple ts)
  | tadt (n : String) (args : List (Ty P)) :
      (∀ x ∈ args, CanonEffs P x) → CanonEffs P (Ty.tadt n args)
  | tfun (ps : List (Ty P)) (r : Ty P) (es : List String) :
      (∀ x ∈ ps, CanonEffs P x) → CanonEffs P r → Canon es →
        CanonEffs P (Ty.tfun ps r es)

-- ============================================================================
-- Lema genérico: elemento ≤ suma de medidas
-- ============================================================================

theorem le_lsum_map {α : Type} (f : α → Nat) (x : α) (xs : List α)
    (hx : x ∈ xs) : f x ≤ lsum (xs.map f) := by
  revert hx
  induction xs with
  | nil => intro hx; exact absurd hx (by simp)
  | cons y ys ih =>
      intro hx
      cases List.mem_cons.mp hx with
      | inl hxy => cases hxy; exact Nat.le_add_right _ _
      | inr hys => exact Nat.le_trans (ih hys) (Nat.le_add_left _ _)

-- ============================================================================
-- Inversas de listas (hipótesis puntual; inducción sobre la lista)
-- ============================================================================

theorem bToPatListRT {P : Type} (ps : List (Pat P))
    (h : ∀ x ∈ ps, bToPat (patToB x) = some x) :
    bToPatList (ps.map patToB) = some ps := by
  induction ps with
  | nil => simp [bToPatList]
  | cons y ys ih =>
      have hy : bToPat (patToB y) = some y := h y List.mem_cons_self
      have hys : bToPatList (ys.map patToB) = some ys :=
        ih (fun z hz => h z (List.mem_cons_of_mem y hz))
      simp [bToPatList, hy, hys]

theorem bToTermListRT {P : Type} (ts : List (Term P))
    (h : ∀ x ∈ ts, bToTerm (termToB x) = some x) :
    bToTermList (ts.map termToB) = some ts := by
  induction ts with
  | nil => simp [bToTermList]
  | cons y ys ih =>
      have hy : bToTerm (termToB y) = some y := h y List.mem_cons_self
      have hys : bToTermList (ys.map termToB) = some ys :=
        ih (fun z hz => h z (List.mem_cons_of_mem y hz))
      simp [bToTermList, hy, hys]

theorem bToArmListRT {P : Type} (cs : List (Pat P × Term P))
    (h : ∀ a ∈ cs,
      bToPat (patToB a.1) = some a.1 ∧ bToTerm (termToB a.2) = some a.2) :
    bToArmList (cs.map fun a => BVal.barr [patToB a.1, termToB a.2]) =
      some cs := by
  induction cs with
  | nil => simp [bToArmList]
  | cons a rest ih =>
      have ha := h a List.mem_cons_self
      have hrest := ih (fun b hb => h b (List.mem_cons_of_mem a hb))
      simp [bToArmList, ha.1, ha.2, hrest]

theorem bToStrListRT {P : Type} (ps : List String) :
    bToStrList (ps.map (fun s => BVal.bstr (P := P) s)) = some ps := by
  induction ps with
  | nil => simp [bToStrList]
  | cons s ss ih => simp [bToStrList, bToName, ih]

theorem bToTypeListRT {P : Type} (ts : List (Ty P))
    (h : ∀ x ∈ ts, bToType (typeToB x) = some x) :
    bToTypeList (ts.map typeToB) = some ts := by
  induction ts with
  | nil => simp [bToTypeList]
  | cons y ys ih =>
      have hy : bToType (typeToB y) = some y := h y List.mem_cons_self
      have hys : bToTypeList (ys.map typeToB) = some ys :=
        ih (fun z hz => h z (List.mem_cons_of_mem y hz))
      simp [bToTypeList, hy, hys]

theorem bOfCBListRT {P : Type} (xs : List (BVal P))
    (h : ∀ x ∈ xs, bOfCB (cbOfB x) = some x) :
    bOfCBList (xs.map cbOfB) = some xs := by
  induction xs with
  | nil => simp [bOfCBList]
  | cons y ys ih =>
      have hy : bOfCB (cbOfB y) = some y := h y List.mem_cons_self
      have hys : bOfCBList (ys.map cbOfB) = some ys :=
        ih (fun z hz => h z (List.mem_cons_of_mem y hz))
      simp [bOfCBList, hy, hys]

-- ============================================================================
-- Teoremas principales de ida-y-vuelta (inducción acotada por tamaño:
-- los IH para elementos de listas no los da la inducción estructural)
-- ============================================================================

theorem patRT_aux {P : Type} (n : Nat) :
    ∀ (p : Pat P), pSize p ≤ n → bToPat (patToB p) = some p := by
  induction n with
  | zero =>
      intro p h
      cases p with
      | pint _ => simp [patToB, bToPat]
      | pfloat _ => simp [patToB, bToPat]
      | pstr _ => simp [patToB, bToPat]
      | pbool _ => simp [patToB, bToPat]
      | pwild => simp [patToB, bToPat]
      | pvar _ => simp [patToB, bToPat]
      | pconstr _ _ => simp [pSize] at h <;> omega
      | ptuple _ => simp [pSize] at h <;> omega
  | succ n ih =>
      intro p h
      cases p with
      | pint _ => simp [patToB, bToPat]
      | pfloat _ => simp [patToB, bToPat]
      | pstr _ => simp [patToB, bToPat]
      | pbool _ => simp [patToB, bToPat]
      | pwild => simp [patToB, bToPat]
      | pvar _ => simp [patToB, bToPat]
      | pconstr name ps =>
          have key : ∀ x ∈ ps, bToPat (patToB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map pSize x ps hx
              simp [pSize] at h
              omega)
          simp [patToB, bToPat, bToPatListRT ps key]
      | ptuple ps =>
          have key : ∀ x ∈ ps, bToPat (patToB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map pSize x ps hx
              simp [pSize] at h
              omega)
          simp [patToB, bToPat, bToPatListRT ps key]

/-- **P2 (patrones)**: `b_to_pat (pat_to_b (p)) = p` para todo patrón bien
formado, incondicional y para cualquier payload flotante. -/
theorem patRT {P : Type} (p : Pat P) : bToPat (patToB p) = some p :=
  patRT_aux (pSize p) p (Nat.le_refl _)

theorem termRT_aux {P : Type} (n : Nat) :
    ∀ (t : Term P), tSize t ≤ n → bToTerm (termToB t) = some t := by
  induction n with
  | zero =>
      intro t h
      cases t with
      | eint _ => simp [termToB, bToTerm]
      | efloat _ => simp [termToB, bToTerm]
      | estr _ => simp [termToB, bToTerm]
      | ebool _ => simp [termToB, bToTerm]
      | eunit => simp [termToB, bToTerm]
      | evar _ => simp [termToB, bToTerm]
      | epos _ => simp [termToB, bToTerm]
      | ehash _ => simp [termToB, bToTerm]
      | etuple _ => simp [tSize] at h <;> omega
      | elist _ => simp [tSize] at h <;> omega
      | ecall _ _ => simp [tSize] at h <;> omega
      | elambda _ _ => simp [tSize] at h <;> omega
      | elet _ _ _ => simp [tSize] at h <;> omega
      | eif _ _ _ => simp [tSize] at h <;> omega
      | ematch _ _ => simp [tSize] at h <;> omega
      | ebin _ _ _ => simp [tSize] at h <;> omega
      | eun _ _ => simp [tSize] at h <;> omega
  | succ n ih =>
      intro t h
      cases t with
      | eint _ => simp [termToB, bToTerm]
      | efloat _ => simp [termToB, bToTerm]
      | estr _ => simp [termToB, bToTerm]
      | ebool _ => simp [termToB, bToTerm]
      | eunit => simp [termToB, bToTerm]
      | evar _ => simp [termToB, bToTerm]
      | epos _ => simp [termToB, bToTerm]
      | ehash _ => simp [termToB, bToTerm]
      | etuple ts =>
          have key : ∀ x ∈ ts, bToTerm (termToB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map tSize x ts hx
              simp [tSize] at h
              omega)
          simp [termToB, bToTerm, bToTermListRT ts key]
      | elist ts =>
          have key : ∀ x ∈ ts, bToTerm (termToB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map tSize x ts hx
              simp [tSize] at h
              omega)
          simp [termToB, bToTerm, bToTermListRT ts key]
      | ecall f args =>
          have hf : bToTerm (termToB f) = some f :=
            ih f (by simp [tSize] at h <;> omega)
          have key : ∀ x ∈ args, bToTerm (termToB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map tSize x args hx
              simp [tSize] at h
              omega)
          simp [termToB, bToTerm, bToTermListRT args key, hf]
      | elambda ps body =>
          have hb : bToTerm (termToB body) = some body :=
            ih body (by simp [tSize] at h <;> omega)
          simp [termToB, bToTerm, bToStrListRT ps, hb]
      | elet name init body =>
          have hi : bToTerm (termToB init) = some init :=
            ih init (by simp [tSize] at h <;> omega)
          have hb : bToTerm (termToB body) = some body :=
            ih body (by simp [tSize] at h <;> omega)
          simp [termToB, bToTerm, bToName, hi, hb]
      | eif c t' e' =>
          have hc : bToTerm (termToB c) = some c :=
            ih c (by simp [tSize] at h <;> omega)
          have ht : bToTerm (termToB t') = some t' :=
            ih t' (by simp [tSize] at h <;> omega)
          have he : bToTerm (termToB e') = some e' :=
            ih e' (by simp [tSize] at h <;> omega)
          simp [termToB, bToTerm, hc, ht, he]
      | ematch s cs =>
          simp [tSize] at h
          have hs : bToTerm (termToB s) = some s := ih s (by omega)
          have hA : ∀ a ∈ cs,
              bToPat (patToB a.1) = some a.1 ∧
                bToTerm (termToB a.2) = some a.2 := by
            intro a ha
            have hbound : pSize a.1 + tSize a.2 ≤ tSizeArm cs := by
              have := le_lsum_map (fun (x : Pat P × Term P) =>
                  pSize x.1 + tSize x.2) a cs ha
              rw [← tSizeArm_eq cs] at this
              exact this
            constructor
            · exact patRT_aux n a.1 (by omega)
            · exact ih a.2 (by omega)
          simp [termToB, bToTerm, hs, encArmList_eq, bToArmListRT cs hA]
      | ebin op l r =>
          have hl : bToTerm (termToB l) = some l :=
            ih l (by simp [tSize] at h <;> omega)
          have hr : bToTerm (termToB r) = some r :=
            ih r (by simp [tSize] at h <;> omega)
          simp [termToB, bToTerm, bToName, hl, hr]
      | eun op e =>
          have he : bToTerm (termToB e) = some e :=
            ih e (by simp [tSize] at h <;> omega)
          simp [termToB, bToTerm, bToName, he]

/-- **P2 (términos)**: `b_to_term (term_to_b (t)) = t` para todo término
bien formado, incondicional y para cualquier payload flotante. -/
theorem termRT {P : Type} (t : Term P) : bToTerm (termToB t) = some t :=
  termRT_aux (tSize t) t (Nat.le_refl _)

theorem typeRT_aux {P : Type} (n : Nat) :
    ∀ (t : Ty P), ySize t ≤ n → NoTVars P t → CanonEffs P t →
      bToType (typeToB t) = some t := by
  induction n with
  | zero =>
      intro t h h1 h2
      cases t with
      | i64 => simp [typeToB, bToType]
      | f64 => simp [typeToB, bToType]
      | bool => simp [typeToB, bToType]
      | str => simp [typeToB, bToType]
      | unit => simp [typeToB, bToType]
      | tvar _ => cases h1
      | tlist _ => simp [ySize] at h <;> omega
      | ttuple _ => simp [ySize] at h <;> omega
      | tadt _ _ => simp [ySize] at h <;> omega
      | tfun _ _ _ => simp [ySize] at h <;> omega
  | succ n ih =>
      intro t h h1 h2
      cases t with
      | i64 => simp [typeToB, bToType]
      | f64 => simp [typeToB, bToType]
      | bool => simp [typeToB, bToType]
      | str => simp [typeToB, bToType]
      | unit => simp [typeToB, bToType]
      | tvar _ => cases h1
      | tlist e =>
          cases h1 with
          | tlist _ he =>
              cases h2 with
              | tlist _ ce =>
                  have hr : bToType (typeToB e) = some e :=
                    ih e (by simp [ySize] at h <;> omega) he ce
                  simp [typeToB, bToType, hr]
      | ttuple ts =>
          cases h1 with
          | ttuple _ hNo =>
              cases h2 with
              | ttuple _ hCan =>
                  have key : ∀ x ∈ ts, bToType (typeToB x) = some x := by
                    intro x hx
                    exact ih x
                      (by
                        have := le_lsum_map ySize x ts hx
                        simp [ySize] at h
                        omega)
                      (hNo x hx) (hCan x hx)
                  simp [typeToB, bToType, bToTypeListRT ts key]
      | tadt name args =>
          cases h1 with
          | tadt _ _ hNo =>
              cases h2 with
              | tadt _ _ hCan =>
                  have key : ∀ x ∈ args, bToType (typeToB x) = some x := by
                    intro x hx
                    exact ih x
                      (by
                        have := le_lsum_map ySize x args hx
                        simp [ySize] at h
                        omega)
                      (hNo x hx) (hCan x hx)
                  simp [typeToB, bToType, bToTypeListRT args key]
      | tfun ps r es =>
          cases h1 with
          | tfun _ _ _ hNo hr =>
              cases h2 with
              | tfun _ _ _ hCan hCr hC =>
                  have key : ∀ x ∈ ps, bToType (typeToB x) = some x := by
                    intro x hx
                    exact ih x
                      (by
                        have := le_lsum_map ySize x ps hx
                        simp [ySize] at h
                        omega)
                      (hNo x hx) (hCan x hx)
                  have hret : bToType (typeToB r) = some r :=
                    ih r (by simp [ySize] at h <;> omega) hr hCr
                  simp [typeToB, bToType, bToTypeListRT ps key, hret,
                    bToStrListRT es]

/-- **P2 (tipos)**: `b_to_type (type_to_b (t)) = t` para todo tipo bien
formado SIN variables de tipo libres y con efectos canónicos (estrictamente
crecientes). La ruta TVar (renombrado ADR-013) queda fuera del alcance
mecanizado (ver cabecera). -/
theorem typeRT {P : Type} (t : Ty P) (h1 : NoTVars P t) (h2 : CanonEffs P t) :
    bToType (typeToB t) = some t :=
  typeRT_aux (ySize t) t (Nat.le_refl _) h1 h2

theorem bOfCBRT_aux {P : Type} (n : Nat) :
    ∀ (b : BVal P), cSize b ≤ n → bOfCB (cbOfB b) = some b := by
  induction n with
  | zero =>
      intro b h
      cases b with
      | bint _ => simp [cbOfB, bOfCB]
      | bfloat _ => simp [cbOfB, bOfCB]
      | bstr _ => simp [cbOfB, bOfCB]
      | bbool _ => simp [cbOfB, bOfCB]
      | barr _ => simp [cSize] at h <;> omega
  | succ n ih =>
      intro b h
      cases b with
      | bint _ => simp [cbOfB, bOfCB]
      | bfloat _ => simp [cbOfB, bOfCB]
      | bstr _ => simp [cbOfB, bOfCB]
      | bbool _ => simp [cbOfB, bOfCB]
      | barr xs =>
          have key : ∀ x ∈ xs, bOfCB (cbOfB x) = some x :=
            fun x hx => ih x (by
              have := le_lsum_map cSize x xs hx
              simp [cSize] at h
              omega)
          simp [cbOfB, bOfCB, bOfCBListRT xs key]

/-- **P2 (CBOR de modelo)**: `b_of_CB (cb_of_B (b)) = b` para toda B-val
(el transporte CBOR es inverso exacto a nivel de modelo de datos). -/
theorem cbRT {P : Type} (b : BVal P) : bOfCB (cbOfB b) = some b :=
  bOfCBRT_aux (cSize b) b (Nat.le_refl _)

-- ============================================================================
-- Composición: pipeline completo término/patrón/tipo → B → CBOR → B → valor
-- ============================================================================

theorem termRTcb {P : Type} (t : Term P) :
    Option.bind (bOfCB (cbOfB (termToB t))) bToTerm = some t := by
  rw [cbRT (termToB t)]
  exact termRT t

theorem patRTcb {P : Type} (p : Pat P) :
    Option.bind (bOfCB (cbOfB (patToB p))) bToPat = some p := by
  rw [cbRT (patToB p)]
  exact patRT p

theorem typeRTcb {P : Type} (t : Ty P) (h1 : NoTVars P t)
    (h2 : CanonEffs P t) :
    Option.bind (bOfCB (cbOfB (typeToB t))) bToType = some t := by
  rw [cbRT (typeToB t)]
  exact typeRT t h1 h2

-- ============================================================================
-- Recibo de axiomas (criterio de aceptación: solo axiomas estándar)
-- ============================================================================

#print axioms patRT
#print axioms termRT
#print axioms typeRT
#print axioms cbRT
#print axioms termRTcb
#print axioms patRTcb
#print axioms typeRTcb