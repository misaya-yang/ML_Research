// Literal label-only C++17 exact baseline samplers for head-to-head verification
// against raw_pilot_marked and universal k=2 information-theoretic upper bounds.
// Every baseline accesses ONLY int32 labels from BlockOracle::draw() and its own
// independent std::mt19937_64 PRNG; none ever reads probabilities, CDFs, or V.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <random>
#include <unordered_map>
#include <vector>

namespace {

inline double u01(std::mt19937_64& rng) {
    return static_cast<double>(rng() >> 11) * (1.0 / 9007199254740992.0);
}

struct CapExceeded {};

class BlockOracle {
public:
    BlockOracle(const double* cdf, int32_t V, int64_t cap, int32_t prefetch, uint64_t seed)
        : cdf_(cdf), V_(V), cap_(cap), prefetch_(prefetch), rng_(seed),
          buf_(prefetch), pos_(prefetch), used_(0), paid_(0) {}

    inline int32_t draw() {
        if (pos_ >= static_cast<int32_t>(buf_.size()) || pos_ >= refill_len_) {
            int64_t rem = cap_ - paid_;
            if (rem <= 0) {
                throw CapExceeded{};
            }
            int32_t take = static_cast<int32_t>(std::min<int64_t>(prefetch_, rem));
            for (int32_t i = 0; i < take; ++i) {
                double u = u01(rng_);
                const double* it = std::upper_bound(cdf_, cdf_ + V_, u);
                int32_t tok = static_cast<int32_t>(it - cdf_);
                if (tok >= V_) tok = V_ - 1;
                buf_[i] = tok;
            }
            paid_ += take;
            refill_len_ = take;
            pos_ = 0;
        }
        ++used_;
        return buf_[pos_++];
    }

    int64_t used() const { return used_; }
    int64_t paid() const { return paid_; }

private:
    const double* cdf_;
    int32_t V_;
    int64_t cap_;
    int32_t prefetch_;
    std::mt19937_64 rng_;
    std::vector<int32_t> buf_;
    int32_t pos_;
    int32_t refill_len_ = 0;
    int64_t used_;
    int64_t paid_;
};

// 1. Exact serial Mendo fractional sampler (alpha = 1 + beta, 0 < beta < 1)
static int run_mendo_serial_one_impl(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    double beta, uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    BlockOracle oracle(cdf, V, cap, prefetch, sseed);
    std::mt19937_64 rng(mseed);
    int32_t got = 0;
    try {
        while (got < M) {
            int32_t x = oracle.draw();
            int64_t j = 1;
            while (true) {
                int32_t y = oracle.draw();
                if (y == x) {
                    if (out_labels) out_labels[got] = x;
                    ++got;
                    break;
                }
                if (u01(rng) < beta / static_cast<double>(j)) {
                    break;
                }
                ++j;
            }
        }
    } catch (const CapExceeded&) {
        *out_paid = oracle.paid();
        *out_used = oracle.used();
        return 0;
    }
    *out_paid = oracle.paid();
    *out_used = oracle.used();
    return 1;
}

// 2. Exact k=2 serial pair rejection
static int run_pair_rej_k2_one_impl(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    (void)mseed;
    BlockOracle oracle(cdf, V, cap, prefetch, sseed);
    int32_t got = 0;
    try {
        while (got < M) {
            int32_t x = oracle.draw();
            int32_t y = oracle.draw();
            if (x == y) {
                if (out_labels) out_labels[got] = x;
                ++got;
            }
        }
    } catch (const CapExceeded&) {
        *out_paid = oracle.paid();
        *out_used = oracle.used();
        return 0;
    }
    *out_paid = oracle.paid();
    *out_used = oracle.used();
    return 1;
}

// 3. Exact k=2 T1 optimal-order leave-out batch collision sampler
// (C1_C6_INTEGER_PROOF.md Section 1):
//   - If fixed_B == 0: dyadic schedule B = 2, 4, 8, 16, ... per output (universal optimal order F_2(p))
//   - If fixed_B >= 2: fixed block size B per attempt (still 100% universally exact for all p!)
static int run_leaveout_k2_one_impl(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    int32_t fixed_B, uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    BlockOracle oracle(cdf, V, cap, prefetch, sseed);
    std::mt19937_64 rng(mseed);
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(256);
    int32_t got = 0;
    try {
        while (got < M) {
            int64_t B = (fixed_B >= 2) ? fixed_B : 2;
            while (true) {
                counts.clear();
                for (int64_t i = 0; i < B; ++i) {
                    counts[oracle.draw()]++;
                }
                int64_t W = 0;
                int32_t top1_c = 0, top2_c = 0;
                int32_t top1_tok = -1;
                for (const auto& kv : counts) {
                    int32_t c = kv.second;
                    if (c >= 2) {
                        W += static_cast<int64_t>(c) * (c - 1) / 2;
                    }
                    if (c > top1_c) {
                        top2_c = top1_c;
                        top1_c = c;
                        top1_tok = kv.first;
                    } else if (c > top2_c) {
                        top2_c = c;
                    }
                }
                if (W > 0) {
                    // Sample a uniform monochromatic 2-subset -> label i with prob C(c_i, 2) / W
                    uint64_t target = rng() % static_cast<uint64_t>(W);
                    int64_t acc = 0;
                    int32_t chosen_tok = -1;
                    int32_t chosen_c = 0;
                    for (const auto& kv : counts) {
                        int32_t c = kv.second;
                        if (c >= 2) {
                            acc += static_cast<int64_t>(c) * (c - 1) / 2;
                            if (static_cast<uint64_t>(acc) > target) {
                                chosen_tok = kv.first;
                                chosen_c = c;
                                break;
                            }
                        }
                    }
                    // Residual counts r = c - 2 e_{chosen_tok}
                    int64_t W_r = W - (2LL * chosen_c - 3LL);
                    int32_t max_r = (chosen_tok == top1_tok)
                                        ? std::max(chosen_c - 2, top2_c)
                                        : top1_c;
                    int64_t D_r = W_r + 2LL * max_r + 1LL;
                    // Accept with probability W / D_r
                    if (W == D_r || u01(rng) * static_cast<double>(D_r) < static_cast<double>(W)) {
                        if (out_labels) out_labels[got] = chosen_tok;
                        ++got;
                        break;
                    }
                }
                if (fixed_B < 2) {
                    B = std::min<int64_t>(B * 2, 1LL << 24);
                }
            }
        }
    } catch (const CapExceeded&) {
        *out_paid = oracle.paid();
        *out_used = oracle.used();
        return 0;
    }
    *out_paid = oracle.paid();
    *out_used = oracle.used();
    return 1;
}

} // namespace

extern "C" {

int run_mendo_serial_one(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    double beta, uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    return run_mendo_serial_one_impl(cdf, V, M, cap, prefetch, beta, sseed, mseed, out_paid, out_used, out_labels);
}

void run_mendo_serial_batch(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    double beta, int32_t reps, const uint64_t* sseeds, const uint64_t* mseeds,
    int32_t* out_complete, int64_t* out_paid, int64_t* out_used
) {
    for (int32_t r = 0; r < reps; ++r) {
        out_complete[r] = run_mendo_serial_one_impl(
            cdf, V, M, cap, prefetch, beta, sseeds[r], mseeds[r],
            &out_paid[r], &out_used[r], nullptr
        );
    }
}

int run_pair_rej_k2_one(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    return run_pair_rej_k2_one_impl(cdf, V, M, cap, prefetch, sseed, mseed, out_paid, out_used, out_labels);
}

void run_pair_rej_k2_batch(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    int32_t reps, const uint64_t* sseeds, const uint64_t* mseeds,
    int32_t* out_complete, int64_t* out_paid, int64_t* out_used
) {
    for (int32_t r = 0; r < reps; ++r) {
        out_complete[r] = run_pair_rej_k2_one_impl(
            cdf, V, M, cap, prefetch, sseeds[r], mseeds[r],
            &out_paid[r], &out_used[r], nullptr
        );
    }
}

int run_leaveout_k2_one(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    int32_t fixed_B, uint64_t sseed, uint64_t mseed,
    int64_t* out_paid, int64_t* out_used, int32_t* out_labels
) {
    return run_leaveout_k2_one_impl(cdf, V, M, cap, prefetch, fixed_B, sseed, mseed, out_paid, out_used, out_labels);
}

void run_leaveout_k2_batch(
    const double* cdf, int32_t V, int32_t M, int64_t cap, int32_t prefetch,
    int32_t fixed_B, int32_t reps, const uint64_t* sseeds, const uint64_t* mseeds,
    int32_t* out_complete, int64_t* out_paid, int64_t* out_used
) {
    for (int32_t r = 0; r < reps; ++r) {
        out_complete[r] = run_leaveout_k2_one_impl(
            cdf, V, M, cap, prefetch, fixed_B, sseeds[r], mseeds[r],
            &out_paid[r], &out_used[r], nullptr
        );
    }
}

} // extern "C"
