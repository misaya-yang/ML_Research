import Lean

namespace FractionalPower

-- For a returned word, write multiplicities as 1+b_i. Its collision penalty is
-- M-s = sum b_i.  On a uniform source, each repeated label incurs a factor 1/N.
-- With d=u/v, the excess witness of a run of 1+b_i copies is
-- delta_i = frac(d*(1+b_i)); the following kernel checks the tensorization
-- delta(y)+(M-s) >= M*d, a key step for shared-input joint deadline lower bounds.
def totalExtra : List Nat → Nat
  | [] => 0
  | b :: bs => b + totalExtra bs

def scaledDefect (u v : Nat) : List Nat → Nat
  | [] => 0
  | b :: bs => (u*(b+1)) % v + scaledDefect u v bs

private theorem oneBlock (u v b : Nat) (hu : u < v) :
    u*(b+1) ≤ (u*(b+1)) % v + v*b := by
  have hb : 0 < b+1 := by omega
  have hv : 0 < v := by omega
  have lt : u*(b+1) < (b+1)*v := by
    rw [Nat.mul_comm (b+1) v]
    exact Nat.mul_lt_mul_of_pos_right hu hb
  have hh := (Nat.div_lt_iff_lt_mul hv).mpr lt
  have hh' : (u*(b+1)) / v ≤ b := by omega
  have hm := Nat.mul_le_mul_left v hh'
  have he := Nat.mod_add_div (u*(b+1)) v
  omega

theorem collisionDefectTensor (u v : Nat) (hu : u < v) (bs : List Nat) :
    u*(totalExtra bs + bs.length) ≤ scaledDefect u v bs + v*totalExtra bs := by
  induction bs with
  | nil => simp [totalExtra, scaledDefect]
  | cons b bs ih =>
    calc
      u*(totalExtra (b::bs) + (b::bs).length)
          = u*((b+1) + (totalExtra bs + bs.length)) := by
              simp only [totalExtra, List.length_cons, Nat.succ_eq_add_one]
              ac_rfl
      _ = u*(b+1) + u*(totalExtra bs+bs.length) := Nat.mul_add _ _ _
      _ ≤ ((u*(b+1))%v + v*b) + (scaledDefect u v bs + v*totalExtra bs) :=
          Nat.add_le_add (oneBlock u v b hu) ih
      _ = scaledDefect u v (b::bs) + v*totalExtra (b::bs) := by
            simp only [scaledDefect, totalExtra, Nat.mul_add]
            ac_rfl

#print axioms collisionDefectTensor
end FractionalPower
