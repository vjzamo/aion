/-!
# P1 — Soundness del núcleo puro de AION (FASE 3, verificación mecánica)

Subconjunto VERIFICADO (documentado en docs/AION_FORMAL_SEMANTICS.md):
enteros (Nat, adición total), booleanos, funciones, let e if. Sin efectos
(en el lenguaje completo los efectos son trampas etiquetadas — ver esbozo
P1 en el mismo documento).

- Sintaxis con índices de De Bruijn (sin nombres → sin capturas).
- Semántica big-step con entornos y closures (sin sustitución).
- Teorema: si `Γ ⊢ e : τ` (con el entorno bien tipado respecto a Γ) y
  `e ⇓ v`, entonces `v : τ`. En forma big-step esto equivale a
  progresión+preservación: un programa bien tipado nunca produce un
  valor mal tipado.

Verificación mecánica: `lean CoreSoundness.lean` (Lean 4.35.0).
-/

/-- Tipos del núcleo verificado. -/
inductive Ty where
  | int | bool
  | arrow (a r : Ty)

/-- Términos del núcleo verificado (De Bruijn). -/
inductive Term where
  | kint (v : Nat)
  | kbool (b : Bool)
  | var (n : Nat)
  | lam (a : Ty) (b : Term)
  | app (f a : Term)
  | letin (i b : Term)
  | ifz (c t e : Term)
  | add (x y : Term)

/-- Valores: constantes y closures con entorno capturado. -/
inductive Value where
  | vint (v : Nat)
  | vbool (b : Bool)
  | vclo (a : Ty) (b : Term) (ρ : List Value)

/-- Semántica big-step. -/
inductive Eval : List Value → Term → Value → Prop where
  | kint (ρ : List Value) (k : Nat) : Eval ρ (.kint k) (.vint k)
  | kbool (ρ : List Value) (b : Bool) : Eval ρ (.kbool b) (.vbool b)
  | var (ρ : List Value) (n : Nat) (v : Value) : ρ[n]? = some v → Eval ρ (.var n) v
  | lam (ρ : List Value) (a : Ty) (b : Term) : Eval ρ (.lam a b) (.vclo a b ρ)
  | app (ρ : List Value) (f a : Term) (a' : Ty) (body : Term) (ρ' : List Value) (v r : Value) :
      Eval ρ f (.vclo a' body ρ') →
      Eval ρ a v →
      Eval (v :: ρ') body r →
      Eval ρ (.app f a) r
  | letin (ρ : List Value) (i b : Term) (v r : Value) :
      Eval ρ i v → Eval (v :: ρ) b r → Eval ρ (.letin i b) r
  | ifzT (ρ : List Value) (c t e : Term) (r : Value) :
      Eval ρ c (.vbool true) → Eval ρ t r → Eval ρ (.ifz c t e) r
  | ifzF (ρ : List Value) (c t e : Term) (r : Value) :
      Eval ρ c (.vbool false) → Eval ρ e r → Eval ρ (.ifz c t e) r
  | add (ρ : List Value) (x y : Term) (m n : Nat) :
      Eval ρ x (.vint m) → Eval ρ y (.vint n) → Eval ρ (.add x y) (.vint (m + n))

/-- Tipado de términos (Γ implícito: índice, no campo). -/
inductive HasTy : List Ty → Term → Ty → Prop where
  | kint {Γ : List Ty} (k : Nat) : HasTy Γ (.kint k) .int
  | kbool {Γ : List Ty} (b : Bool) : HasTy Γ (.kbool b) .bool
  | var {Γ : List Ty} {n : Nat} {τ : Ty} : Γ[n]? = some τ → HasTy Γ (.var n) τ
  | lam {Γ : List Ty} {a r : Ty} {b : Term} : HasTy (a :: Γ) b r → HasTy Γ (.lam a b) (.arrow a r)
  | app {Γ : List Ty} {f a : Term} {a' r : Ty} :
      HasTy Γ f (.arrow a' r) → HasTy Γ a a' → HasTy Γ (.app f a) r
  | letin {Γ : List Ty} {i b : Term} {τ r : Ty} :
      HasTy Γ i τ → HasTy (τ :: Γ) b r → HasTy Γ (.letin i b) r
  | ifz {Γ : List Ty} {c t e : Term} {τ : Ty} :
      HasTy Γ c .bool → HasTy Γ t τ → HasTy Γ e τ → HasTy Γ (.ifz c t e) τ
  | add {Γ : List Ty} {x y : Term} :
      HasTy Γ x .int → HasTy Γ y .int → HasTy Γ (.add x y) .int

mutual
  inductive VHasTy : Value → Ty → Prop where
    | vint (k : Nat) : VHasTy (.vint k) .int
    | vbool (b : Bool) : VHasTy (.vbool b) .bool
    | vclo {Γ : List Ty} {a r : Ty} {b : Term} {ρ : List Value} :
        EnvHasTy Γ ρ → HasTy (a :: Γ) b r → VHasTy (.vclo a b ρ) (.arrow a r)

  inductive EnvHasTy : List Ty → List Value → Prop where
    | nil : EnvHasTy [] []
    | cons {Γ : List Ty} {ρ : List Value} {τ : Ty} {v : Value} :
        VHasTy v τ → EnvHasTy Γ ρ → EnvHasTy (τ :: Γ) (v :: ρ)
end

/-- El tipado del entorno (inductiva cons) da el tipado por lookup. -/
theorem envGet : ∀ {Γ : List Ty} {ρ : List Value} {n : Nat} {τ : Ty} {v : Value},
    Γ[n]? = some τ → ρ[n]? = some v → EnvHasTy Γ ρ → VHasTy v τ := by
  intro Γ ρ n
  induction n generalizing Γ ρ with
  | zero =>
      intro τ v hΓ hρ h
      cases h with
      | nil => simp at hΓ
      | cons h0 _ =>
          simp at hΓ hρ ⊢
          subst hΓ
          subst hρ
          exact h0
  | succ m ih =>
      intro τ v hΓ hρ h
      cases h with
      | nil => simp at hΓ
      | cons _ hrest =>
          simp at hΓ hρ
          exact ih hΓ hρ hrest

/-- Teorema principal (P1): soundness big-step del núcleo puro.
    Si `Γ ⊢ e : τ` con entorno bien tipado y `e ⇓ v`, entonces `v : τ`. -/
theorem soundness : ∀ {ρ : List Value} {e : Term} {v : Value},
    Eval ρ e v → ∀ {Γ : List Ty} {τ : Ty},
    EnvHasTy Γ ρ → HasTy Γ e τ → VHasTy v τ := by
  intro ρ e v ev
  induction ev with
  | kint => intro Γ τ _ ht; cases ht; exact VHasTy.vint _
  | kbool => intro Γ τ _ ht; cases ht; exact VHasTy.vbool _
  | @var ρ n v hv =>
      intro Γ τ henv ht
      cases ht with
      | var hΓ => exact envGet hΓ hv henv
  | @lam ρ a b =>
      intro Γ τ henv ht
      cases ht with
      | lam hb => exact VHasTy.vclo henv hb
  | @app ρ f a a' body ρ' v r evf eva evb ihf iha ihb =>
      intro Γ τ henv ht
      cases ht with
      | app hf ha =>
          cases ihf henv hf with
          | vclo henv' hbody =>
              exact ihb (EnvHasTy.cons (iha henv ha) henv') hbody
  | @letin ρ i b v r evi evb ihi ihb =>
      intro Γ τ henv ht
      cases ht with
      | letin hi hb => exact ihb (EnvHasTy.cons (ihi henv hi) henv) hb
  | @ifzT ρ c t e r h1 h2 ih1 ih2 =>
      intro Γ τ henv ht
      cases ht with
      | ifz _ ht' _ => exact ih2 henv ht'
  | @ifzF ρ c t e r h1 h2 ih1 ih2 =>
      intro Γ τ henv ht
      cases ht with
      | ifz _ _ he' => exact ih2 henv he'
  | add =>
      intro Γ τ henv ht
      cases ht
      exact VHasTy.vint _

#print axioms soundness
