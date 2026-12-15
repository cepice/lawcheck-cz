/-!
# lawcheck-cz – formální jádro kontrol odkazů

Tento modul formalizuje jádro toho, co kontroluje pipeline v `scripts/` a `formal/`:
odkaz mezi ustanoveními je *visutý*, když cílové ustanovení v době platnosti
odkazujícího znění už neexistuje.

Neurčité právní pojmy („přiměřený", „bez zbytečného odkladu") zůstávají
neinterpretované – formalizuje se jen kontrolovatelná kostra: existence
ustanovení, časové intervaly a struktura odkazů (viz `docs/method.md`).

Datumy jsou `Nat` ve tvaru `YYYYMMDD`, takže číselné porovnání odpovídá
chronologickému (pro roky 1000–9999).
-/

namespace Lawcheck

/-- Ustanovení aktu: akt (např. `183/2006 Sb.`) a cesta v aktu (např. `§ 184h odst. 5`). -/
structure Provision where
  act : String
  path : String
  deriving Repr, DecidableEq

/-- Život ustanovení: existuje na intervalu `[from_, to_)`. -/
structure Life where
  prov : Provision
  from_ : Nat
  to_ : Nat
  deriving Repr

/-- Odkaz: zdrojové ustanovení cituje cílové, po dobu `[inForceFrom, inForceTo)`. -/
structure Reference where
  src : Provision
  tgt : Provision
  inForceFrom : Nat
  inForceTo : Nat
  deriving Repr

/-- Odkaz a život cíle se časově překrývají. -/
def Overlaps (r : Reference) (l : Life) : Prop :=
  r.tgt = l.prov ∧ r.inForceFrom < l.to_ ∧ l.from_ < r.inForceTo

/-- Odkaz je visutý, když cíl skončil dřív, než odkazující znění nabylo účinnosti. -/
def Dangling (r : Reference) (l : Life) : Prop :=
  r.tgt = l.prov ∧ l.to_ ≤ r.inForceFrom

/-- Visutý odkaz se s životem cíle nepřekrývá. -/
theorem dangling_not_overlaps (r : Reference) (l : Life) (h : Dangling r l) :
    ¬ Overlaps r l := by
  intro ⟨_, hlt, _⟩
  exact absurd hlt (Nat.not_lt.mpr h.2)

/-- Cíl v žádném ze známých životů nikdy neexistoval. -/
def NeverExisted (r : Reference) (lives : List Life) : Prop :=
  ∀ l ∈ lives, l.prov ≠ r.tgt

/-- Nikdy neexistující cíl nemůže být v žádném životě překryt. -/
theorem neverExisted_no_overlap (r : Reference) (lives : List Life)
    (h : NeverExisted r lives) : ∀ l ∈ lives, ¬ Overlaps r l := by
  intro l hl hov
  exact h l hl hov.1.symm

/-- Zdroj a cíl jsou totéž ustanovení (self-reference – kandidát, ne nutně vada). -/
def SelfReference (r : Reference) : Prop :=
  r.src = r.tgt

/-- Ustanovení existuje v čase `t`. -/
def InForceAt (l : Life) (t : Nat) : Prop :=
  l.from_ ≤ t ∧ t < l.to_

/-- Cíl visutého odkazu v době odkazu neexistuje. -/
theorem dangling_target_not_in_force (r : Reference) (l : Life) (h : Dangling r l) :
    ¬ InForceAt l r.inForceFrom := by
  intro ⟨_, hlt⟩
  exact absurd hlt (Nat.not_lt.mpr h.2)

/-- Cíl, který nikdy neexistoval, nemůže být visutý v žádném životě. -/
theorem neverExisted_not_dangling (r : Reference) (lives : List Life)
    (h : NeverExisted r lives) : ∀ l ∈ lives, ¬ Dangling r l := by
  intro l hl hd
  exact h l hl hd.1.symm

/-- Rozhodovací kontrola visutých odkazů (běží v prohlížeči dat). -/
def anyDangling (r : Reference) (lives : List Life) : Bool :=
  lives.any fun l => decide (r.tgt = l.prov) && decide (l.to_ ≤ r.inForceFrom)

/-- Kontrola `anyDangling` rozhodne přesně predikát `Dangling`. -/
theorem anyDangling_spec (r : Reference) (lives : List Life) :
    anyDangling r lives = true ↔ ∃ l ∈ lives, Dangling r l := by
  simp [anyDangling, Dangling, List.any_eq_true]

end Lawcheck
