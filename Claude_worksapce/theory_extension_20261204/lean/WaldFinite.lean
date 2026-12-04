import Lean

namespace FractionalPower

-- A multiset directory of equally likely tickets encodes any finite rational
-- categorical law. Repeated tickets may have the same label. The next decision
-- is allowed to read the COMPLETE history, not just the distinguished label.
def sumOver {A : Type} (s : List A) (f : A → Nat) : Nat :=
  match s with
  | []     => 0
  | i :: t => f i + sumOver t f

private theorem transfer {A : Type} (s : List A) (a b : Nat) (f g : A → Nat)
    (H : ∀ i, a * f i = b * g i) : a * sumOver s f = b * sumOver s g := by
  induction s with
  | nil => simp [sumOver]
  | cons i t ih =>
    simp only [sumOver, Nat.mul_add, H i, ih]

-- Each value is an unnormalised expected value on all words of the
-- given horizon (denominator D^depth). "go xs" decides BEFORE the next draw.
def timeNum {A : Type} (s : List A) (go : List A → Bool) : Nat → List A → Nat
  | 0, _       => 0
  | n+1, hist  =>
    if go hist then
      s.length^(n+1) + sumOver s (fun i => timeNum s go n (i :: hist))
    else 0

def hitNum {A : Type} (s : List A) (isHit : A → Bool) (go : List A → Bool) :
    Nat → List A → Nat
  | 0, _       => 0
  | n+1, hist  =>
    if go hist then
      sumOver s (fun i => if isHit i then 1 else 0) * s.length^n
        + sumOver s (fun i => hitNum s isHit go n (i :: hist))
    else 0

-- Exact bounded stopped-count Wald identity for every prefix stopping rule
-- and horizon. No probabilistic equalities or oracle correctness are premises.
theorem boundedWald {A : Type} (s : List A) (isHit : A → Bool)
    (go : List A → Bool) (depth : Nat) (hist : List A) :
    s.length * hitNum s isHit go depth hist =
      sumOver s (fun i => if isHit i then 1 else 0) * timeNum s go depth hist := by
  induction depth generalizing hist with
  | zero => simp [hitNum, timeNum]
  | succ n ih =>
    let m := sumOver s (fun i => if isHit i then 1 else 0)
    have child :=
      transfer s s.length m (fun i => hitNum s isHit go n (i :: hist))
        (fun i => timeNum s go n (i :: hist)) (fun i => ih (i :: hist))
    have now : s.length * (m * s.length^n) = m * s.length^(n+1) := by
      rw [Nat.pow_succ]
      ac_rfl
    cases h : go hist <;> simp only [hitNum, timeNum, h, Bool.false_eq_true,
      if_false, if_true, Nat.mul_zero, Nat.mul_add]
    exact congr (congrArg Nat.add now) child

-- Comparing a uniform ticket in 1..r to the terminal count c converts the
-- bounded unbiased statistic into a Bernoulli coin, with no rounding error.
def winningTickets (c : Nat) : Nat → Nat
  | 0     => 0
  | r + 1 => winningTickets c r + (if r < c then 1 else 0)

theorem winningTickets_min (c r : Nat) : winningTickets c r = min c r := by
  induction r with
  | zero => simp [winningTickets]
  | succ r ih =>
    simp only [winningTickets, ih, Nat.min_def]
    split <;> split <;> split <;> omega

theorem winningTickets_full (c r : Nat) (h : c ≤ r) : winningTickets c r = c := by
  rw [winningTickets_min, Nat.min_eq_left h]

#print axioms boundedWald
#print axioms winningTickets_full
end FractionalPower
