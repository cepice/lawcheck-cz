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

end Lawcheck
