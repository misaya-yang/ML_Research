import Lean

namespace FractionalPower

-- A positive polynomial with natural coefficients: one leading-degree ticket
-- and a finite list of other monomial tickets, all of degree at most the lead.
-- Repetition represents coefficients, including arbitrary rational coefficients
-- after clearing a common denominator across the two event polynomials.
structure PosPoly where
  lead : Nat
  other : List Nat
  cap : ∀ j, j ∈ other → j ≤ lead

private def evalSum (t : Nat) : List Nat → Nat
  | []      => 0
  | j :: js => t^j + evalSum t js

def PosPoly.eval (P : PosPoly) (t : Nat) : Nat :=
  t^P.lead + evalSum t P.other

private theorem sum_upper (js : List Nat) (t D : Nat) (ht : 0 < t)
    (H : ∀ j, j ∈ js → j ≤ D) : evalSum t js ≤ js.length * t^D := by
  induction js with
  | nil => simp [evalSum]
  | cons j js ih =>
    have hj : j ≤ D := H j (by simp)
    have hr : evalSum t js ≤ js.length * t^D := ih (fun i hi => H i (by simp [hi]))
    have hp := Nat.pow_le_pow_right ht hj
    simp only [evalSum, List.length_cons, Nat.succ_mul]
    omega

private theorem poly_bounds (P : PosPoly) (t : Nat) (ht : 0 < t) :
    t^P.lead ≤ P.eval t ∧ P.eval t ≤ (P.other.length+1)*t^P.lead := by
  have hh := sum_upper P.other t P.lead ht P.cap
  simp [PosPoly.eval, Nat.add_mul]
  omega

-- Leading exponents cannot differ if their integer powers stay within
-- a constant factor all the way out the positive integers.
theorem power_growth (a b C : Nat)
    (H : ∀ t, 0 < t → t^a ≤ C*t^b) : a ≤ b := by
  apply Classical.byContradiction
  intro hn
  have hba : b+1 ≤ a := by omega
  let t := C+2
  have ht : 0 < t := by dsimp [t]; omega
  have hCt : C < t := by dsimp [t]; omega
  have h1 := Nat.mul_lt_mul_of_pos_right hCt (Nat.pow_pos (n := b) ht)
  have h2 := Nat.pow_le_pow_right ht hba
  rw [Nat.pow_succ, Nat.mul_comm (t^b) t] at h2
  have h3 := H t ht
  omega

-- Purely arithmetic bridge, applicable even to real terminal probabilities
-- once the two Archimedean polynomial growth envelopes have been supplied.
theorem orderDivides {d e u v c₁ c₂ : Nat}
    (h₁ : ∀ t, 0 < t → t^(d*v) ≤ c₁*t^(u+e*v))
    (h₂ : ∀ t, 0 < t → t^(u+e*v) ≤ c₂*t^(d*v)) : v ∣ u := by
  have eq := Nat.le_antisymm (power_growth _ _ _ h₁) (power_growth _ _ _ h₂)
  have hd : v ∣ d*v := Nat.dvd_mul_left _ _
  have he : v ∣ e*v := Nat.dvd_mul_left _ _
  exact (Nat.dvd_add_iff_left he).mpr (eq ▸ hd)

-- Two probabilities of delivering different labels by a hard deadline are
-- finite nonnegative event polynomials after homogenisation. Exact conditional
-- output would force their quotient to be t^(u/v) at every integer t>0.
theorem noFractionalQuotient (P Q : PosPoly) (u v : Nat) (hn : ¬ v ∣ u) :
    ¬ (∀ t, 0 < t → (P.eval t)^v = t^u*(Q.eval t)^v) := by
  intro h
  apply hn
  apply orderDivides (d := P.lead) (e := Q.lead)
    (c₁ := (Q.other.length+1)^v) (c₂ := (P.other.length+1)^v)
  · intro t ht
    obtain ⟨pa, _⟩ := poly_bounds P t ht
    obtain ⟨_, qb⟩ := poly_bounds Q t ht
    calc
      t^(P.lead*v) = (t^P.lead)^v := Nat.pow_mul _ _ _
      _ ≤ (P.eval t)^v := Nat.pow_le_pow_left pa _
      _ = t^u*(Q.eval t)^v := h t ht
      _ ≤ t^u*((Q.other.length+1)*t^Q.lead)^v :=
        Nat.mul_le_mul_left _ (Nat.pow_le_pow_left qb _)
      _ = (Q.other.length+1)^v*t^(u+Q.lead*v) := by
        rw [Nat.mul_pow, Nat.pow_add, Nat.pow_mul]
        ac_rfl
  · intro t ht
    obtain ⟨_, pb⟩ := poly_bounds P t ht
    obtain ⟨qa, _⟩ := poly_bounds Q t ht
    calc
      t^(u+Q.lead*v) = t^u*(t^Q.lead)^v := by rw [Nat.pow_add, Nat.pow_mul]
      _ ≤ t^u*(Q.eval t)^v := Nat.mul_le_mul_left _ (Nat.pow_le_pow_left qa _)
      _ = (P.eval t)^v := (h t ht).symm
      _ ≤ ((P.other.length+1)*t^P.lead)^v := Nat.pow_le_pow_left pb _
      _ = (P.other.length+1)^v*t^(P.lead*v) := by rw [Nat.mul_pow, Nat.pow_mul]

-- Convert a nonempty *actual list* of successful cylinders to a PosPoly,
-- without any hypothesis about a coefficient, leading term or degree.
private def addMono (j : Nat) (P : PosPoly) : PosPoly :=
  if h : P.lead ≤ j then
    ⟨j, P.lead :: P.other, by
      intro k hk
      simp only [List.mem_cons] at hk
      exact hk.elim (fun he => he ▸ h) (fun hh => Nat.le_trans (P.cap _ hh) h)⟩
  else
    ⟨P.lead, j :: P.other, by
      intro k hk
      simp only [List.mem_cons] at hk
      exact hk.elim (fun he => by omega) (fun hh => P.cap _ hh)⟩

private theorem addMono_eval (j : Nat) (P : PosPoly) (t : Nat) :
    (addMono j P).eval t = t^j + P.eval t := by
  unfold addMono
  split <;> simp [PosPoly.eval, evalSum, Nat.add_comm, Nat.add_assoc, Nat.add_left_comm]

private def build (j : Nat) : List Nat → PosPoly
  | []       => ⟨j, [], by simp⟩
  | i :: is  => addMono i (build j is)

private theorem build_eval (j t : Nat) (js : List Nat) :
    (build j js).eval t = t^j + evalSum t js := by
  induction js with
  | nil => simp [build, PosPoly.eval, evalSum]
  | cons i is ih =>
    simp only [build, addMono_eval, ih, evalSum]
    ac_rfl

-- For each positive private-seed/output cylinder list the number of copies
-- of one distinguished input atom. Rational randomized terminal rules have
-- precisely these event weights after clearing one common seed denominator.
theorem noFractionalCylinderRatio (left right : Nat) (ls rs : List Nat)
    (u v : Nat) (hn : ¬ v ∣ u) :
    ¬ (∀ t, 0 < t → (t^left + evalSum t ls)^v =
      t^u * (t^right + evalSum t rs)^v) := by
  intro H
  apply noFractionalQuotient (build left ls) (build right rs) u v hn
  intro t ht
  rw [build_eval, build_eval]
  exact H t ht

#print axioms noFractionalCylinderRatio
#print axioms orderDivides
#print axioms noFractionalQuotient
end FractionalPower
