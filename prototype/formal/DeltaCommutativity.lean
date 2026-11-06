/-!
# P3 — Conmutabilidad de deltas sobre nombres disjuntos (AION/D v0.2)

Modelo formal del protocolo D: estado = mapa parcial `Name → Content`
(el contenido abstractamente es el hash de la definición). Las operaciones
con guardas (`replace` exige hash actual = `from`) aplican en `Option`.

Teoremas (verificación mecánica, Lean 4.35.0, sin axiomas clásicos):
1. `upd_comm`        — actualizaciones sobre nombres disjuntos conmutan.
2. `replace_rejects` / `replace_accepts` — semántica exacta de la guarda.
3. `guarded_comm`    — dos ops disjuntas que triunfan en ambos órdenes
                        producen el MISMO estado final.
Corresponde a la propiedad P3 de docs/AION_FORMAL_SEMANTICS.md; la
implementación de referencia es prototype/aioncore/delta.py (testeada con
permutaciones y fuzzing). La extensión a listas arbitrarias es inducción
sobre permutaciones usando el teorema de pares (quedan los dos lemas de
estado intermedio como base del argumento).
-/

def Name := Nat
def Content := Nat

instance : BEq Name := inferInstanceAs (BEq Nat)
instance : BEq Content := inferInstanceAs (BEq Nat)
instance : DecidableEq Name := inferInstanceAs (DecidableEq Nat)
instance : DecidableEq Content := inferInstanceAs (DecidableEq Nat)

/-- Operaciones del protocolo D. -/
inductive Op where
  | add (n : Name) (c : Content)
  | replace (n : Name) (from_ : Content) (to_ : Content)
  | deprecate (n : Name)

/-- Nombre objetivo: una op toca SOLO su nombre. -/
def Op.name : Op → Name
  | .add n _ => n
  | .replace n _ _ => n
  | .deprecate n => n

/-- Valor que la op escribe cuando tiene éxito. -/
def Op.val : Op → Option Content
  | .add _ c => some c
  | .replace _ _ t => some t
  | .deprecate _ => none

def State := Name → Option Content

def upd (s : State) (n : Name) (v : Option Content) : State :=
  fun m => if m = n then v else s m

/-- Aplicación con guardas: `replace` exige hash actual = `from`. -/
def applyGuarded (s : State) (op : Op) : Option State :=
  match op with
  | .add n c => some (upd s n (some c))
  | .replace n f t =>
      match s n with
      | some cur => if cur = f then some (upd s n (some t)) else none
      | none => none
  | .deprecate n => some (upd s n none)

/-- Composición de dos ops (la de la izquierda primero). -/
def apply2 (s : State) (a b : Op) : Option State :=
  (applyGuarded s a).bind fun s1 => applyGuarded s1 b

/-- Los nombres distintos no se ven afectados por una actualización. -/
theorem upd_ne (s : State) (n m : Name) (v : Option Content) (h : m ≠ n) :
    upd s n v m = s m := by
  simp only [upd, if_neg h]

/-- Las actualizaciones sobre nombres disjuntos conmutan. -/
theorem upd_comm (s : State) (n m : Name) (v w : Option Content) (hnm : n ≠ m) :
    upd (upd s n v) m w = upd (upd s m w) n v := by
  funext x
  simp only [upd]
  split <;> split <;> simp_all

/-- `replace` rechaza si el hash actual no es el `from` declarado. -/
theorem replace_rejects (s : State) (n : Name) (f t : Content) (h : s n ≠ some f) :
    applyGuarded s (.replace n f t) = none := by
  simp only [applyGuarded]
  cases hn : s n with
  | none => simp [hn]
  | some cur =>
      have : ¬(cur = f) := by
        intro hc; rw [hn] at h; exact h (by rw [hc])
      simp [this]

/-- `replace` acepta y actualiza si el hash actual coincide con `from`. -/
theorem replace_accepts (s : State) (n : Name) (f t : Content) (h : s n = some f) :
    applyGuarded s (.replace n f t) = some (upd s n (some t)) := by
  simp [applyGuarded, h]

/-- Una op con éxito escribe exactamente su valor en SU nombre. -/
theorem apply_success (s : State) (op : Op) (h : applyGuarded s op ≠ none) :
    applyGuarded s op = some (upd s op.name (op.val)) := by
  cases op with
  | add n c => simp [applyGuarded, Op.val, Op.name]
  | deprecate n => simp [applyGuarded, Op.val, Op.name]
  | replace n f t =>
      cases hn : s n with
      | none =>
          have hres : applyGuarded s (Op.replace n f t) = none := by
            simp [applyGuarded, hn]
          exact absurd hres h
      | some cur =>
          by_cases hc : cur = f
          · have hres : applyGuarded s (Op.replace n f t) = some (upd s n (some t)) := by
              simp [applyGuarded, hn, hc]
            exact hres
          · have hres : applyGuarded s (Op.replace n f t) = none := by
              simp [applyGuarded, hn, hc]
            exact absurd hres h

/-- Teorema principal: dos ops disjuntas que triunfan en ambos órdenes
    producen el mismo estado final. -/
theorem guarded_comm (s : State) (a b : Op) (hab : a.name ≠ b.name)
    (h1 : apply2 s a b ≠ none) (h2 : apply2 s b a ≠ none) :
    apply2 s a b = apply2 s b a := by
  simp only [apply2] at h1 h2 ⊢
  have hA : applyGuarded s a ≠ none := by
    cases hz : applyGuarded s a with
    | none => rw [hz] at h1; simp at h1
    | some _ => intro hc; simp at hc
  have hB : applyGuarded s b ≠ none := by
    cases hz : applyGuarded s b with
    | none => rw [hz] at h2; simp at h2
    | some _ => intro hc; simp at hc
  have hsuccA : applyGuarded s a = some (upd s a.name (a.val)) := apply_success s a hA
  have hsuccB : applyGuarded s b = some (upd s b.name (b.val)) := apply_success s b hB
  rw [hsuccA] at h1 ⊢
  rw [hsuccB] at h2 ⊢
  simp only [Option.bind_some] at h1 h2 ⊢
  have hsuccB1 : applyGuarded (upd s a.name (a.val)) b
      = some (upd (upd s a.name (a.val)) b.name (b.val)) :=
    apply_success _ b h1
  have hsuccA2 : applyGuarded (upd s b.name (b.val)) a
      = some (upd (upd s b.name (b.val)) a.name (a.val)) :=
    apply_success _ a h2
  rw [hsuccB1, hsuccA2]
  exact congrArg some (upd_comm s a.name b.name _ _ hab)

#print axioms upd_comm
#print axioms guarded_comm
