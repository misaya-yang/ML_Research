
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <omp.h>
#include <random>
#include <unordered_map>
#include <unordered_set>
#include <vector>

namespace {

inline double u01(std::mt19937_64& rng) {
    return static_cast<double>(rng() >> 11) * (1.0 / 9007199254740992.0);
}

inline int32_t sample_cdf(const double* cdf, int32_t V, std::mt19937_64& rng) {
    double u = u01(rng);
    const double* it = std::upper_bound(cdf, cdf + V, u);
    int32_t tok = static_cast<int32_t>(it - cdf);
    return (tok >= V) ? (V - 1) : tok;
}

class Oracle {
public:
    Oracle(const double* cdf, int32_t V, uint64_t seed)
        : cdf_(cdf), V_(V), rng_(seed), used_(0) {}
    inline int32_t draw() {
        ++used_;
        return sample_cdf(cdf_, V_, rng_);
    }
    int64_t used() const { return used_; }
private:
    const double* cdf_;
    int32_t V_;
    std::mt19937_64 rng_;
    int64_t used_;
};

static int32_t first_collision(Oracle& oracle, int32_t k,
                               std::unordered_map<int32_t, int32_t>& counts) {
    counts.clear();
    while (true) {
        int32_t x = oracle.draw();
        int32_t c = ++counts[x];
        if (c == k) return x;
    }
}

static bool probe_k_collision_le_B(Oracle& oracle, int32_t k, int32_t B) {
    if (B < k) return false;
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(static_cast<size_t>(B) * 2);
    for (int32_t t = 0; t < B; ++t) {
        int32_t x = oracle.draw();
        if (++counts[x] == k) return true;
    }
    return false;
}

static int32_t cftp_exact(Oracle& oracle, int32_t k) {
    if (k == 1) return oracle.draw();
    std::unordered_map<int32_t, int32_t> counts, exc, next_exc;
    counts.reserve(32); exc.reserve(32); next_exc.reserve(32);
    int32_t def = first_collision(oracle, k, counts);
    for (const auto& kv : counts) {
        if (kv.first != def) exc[kv.first] = kv.first;
    }
    while (!exc.empty()) {
        int32_t winner = first_collision(oracle, k, counts);
        auto it_def = exc.find(winner);
        int32_t new_def = (it_def != exc.end()) ? it_def->second : def;
        next_exc.clear();
        for (const auto& kv : counts) {
            auto it = exc.find(kv.first);
            int32_t mapped = (it != exc.end()) ? it->second : def;
            if (mapped != new_def) next_exc[kv.first] = mapped;
        }
        exc.swap(next_exc);
        def = new_def;
    }
    return def;
}

static int32_t cftp_mendo_one(Oracle& oracle, std::mt19937_64& rng,
                              int32_t k, int32_t bnum, int32_t bden) {
    if (bnum == 0) return cftp_exact(oracle, k);
    while (true) {
        int32_t x = cftp_exact(oracle, k);
        int64_t j = 1;
        while (true) {
            if (oracle.draw() == x) return x;
            uint64_t den = static_cast<uint64_t>(bden) * static_cast<uint64_t>(j);
            if ((rng() % den) < static_cast<uint64_t>(bnum)) break;
            ++j;
        }
    }
}

static int32_t image_wald_one(Oracle& oracle, std::mt19937_64& rng,
                              int32_t k, int32_t bnum, int32_t bden, int32_t r) {
    if (bnum == 0) return cftp_exact(oracle, k);
    if (k == 1) {
        while (true) {
            int32_t x = oracle.draw();
            int64_t j = 1;
            while (true) {
                if (r == 1) {
                    if (oracle.draw() == x) return x;
                } else {
                    int32_t rank = 1 + static_cast<int32_t>(rng() % static_cast<uint64_t>(r));
                    std::unordered_map<int32_t, int32_t> g;
                    g.reserve(16);
                    int32_t xh = 0;
                    while (true) {
                        int32_t y = oracle.draw();
                        if (y == x && ++xh == rank) return x;
                        if (++g[y] == r) {
                            if (xh >= rank) return x;
                            break;
                        }
                    }
                }
                uint64_t den = static_cast<uint64_t>(bden) * static_cast<uint64_t>(j);
                if ((rng() % den) < static_cast<uint64_t>(bnum)) break;
                ++j;
            }
        }
    }
    std::unordered_map<int32_t, int32_t> seen, exc, next_exc, gate;
    std::unordered_set<int32_t> image, possible_accept;
    seen.reserve(32); exc.reserve(32); next_exc.reserve(32);
    gate.reserve(32); image.reserve(32); possible_accept.reserve(16);

    while (true) {
        int32_t def = first_collision(oracle, k, seen);
        exc.clear();
        image.clear();
        for (const auto& kv : seen) {
            image.insert(kv.first);
            if (kv.first != def) exc[kv.first] = kv.first;
        }
        int64_t j = 1;
        while (true) {
            int32_t rank = (r == 1) ? 1 : (1 + static_cast<int32_t>(rng() % static_cast<uint64_t>(r)));
            gate.clear();
            possible_accept.clear();
            bool closed = false;
            while (true) {
                if (!possible_accept.empty()) {
                    if (exc.empty()) return def;
                    int32_t winner = first_collision(oracle, k, seen);
                    auto it_def = exc.find(winner);
                    int32_t next_def = (it_def != exc.end()) ? it_def->second : def;
                    next_exc.clear();
                    image.clear();
                    image.insert(next_def);
                    for (const auto& kv : seen) {
                        auto it = exc.find(kv.first);
                        int32_t mapped = (it != exc.end()) ? it->second : def;
                        if (mapped != next_def) {
                            next_exc[kv.first] = mapped;
                            image.insert(mapped);
                        }
                    }
                    exc.swap(next_exc);
                    def = next_def;
                    for (auto pit = possible_accept.begin(); pit != possible_accept.end(); ) {
                        if (image.find(*pit) == image.end()) pit = possible_accept.erase(pit);
                        else ++pit;
                    }
                } else if (closed) {
                    break;
                } else {
                    int32_t y = oracle.draw();
                    int32_t cnt = ++gate[y];
                    if (cnt == rank && image.find(y) != image.end()) {
                        possible_accept.insert(y);
                    }
                    closed = (cnt == r);
                }
            }
            uint64_t den = static_cast<uint64_t>(bden) * static_cast<uint64_t>(j);
            if ((rng() % den) < static_cast<uint64_t>(bnum)) break;
            ++j;
        }
    }
}

} // namespace

extern "C" {

// arm_id: 0=iclr_s8, 1=lazy_r1, 2=image_r2, 3=image_rk, 4=adapt(B)
void run_arm_batch_omp(
    const double* cdf, int32_t V, int32_t arm_id,
    int32_t k, int32_t bnum, int32_t bden, int32_t B_probe,
    int32_t M, int32_t reps, uint64_t base_seed,
    int64_t* out_costs, int32_t* out_first_labels, int32_t* out_probe_hits
) {
    #pragma omp parallel for schedule(dynamic, 4)
    for (int32_t rep = 0; rep < reps; ++rep) {
        uint64_t sseed = base_seed ^ (static_cast<uint64_t>(rep) * 0x9e3779b97f4a7c15ULL + 1ULL);
        uint64_t mseed = (base_seed + 0xbf58476d1ce4e5b9ULL) ^ (static_cast<uint64_t>(rep) * 0x94d049bb133111ebULL);
        Oracle oracle(cdf, V, sseed);
        std::mt19937_64 rng(mseed);
        int32_t hit = 0;
        int32_t chosen_r = k;
        if (arm_id == 4) {
            if (k >= 2) {
                hit = probe_k_collision_le_B(oracle, k, B_probe) ? 1 : 0;
                chosen_r = hit ? 1 : k;
            } else {
                chosen_r = 1;
            }
        }
        int32_t first_tok = -1;
        for (int32_t m = 0; m < M; ++m) {
            int32_t tok = -1;
            if (arm_id == 0) tok = cftp_mendo_one(oracle, rng, k, bnum, bden);
            else if (arm_id == 1) tok = image_wald_one(oracle, rng, k, bnum, bden, 1);
            else if (arm_id == 2) tok = image_wald_one(oracle, rng, k, bnum, bden, (k >= 2 ? 2 : 1));
            else if (arm_id == 3) tok = image_wald_one(oracle, rng, k, bnum, bden, k);
            else tok = image_wald_one(oracle, rng, k, bnum, bden, chosen_r);
            if (m == 0) first_tok = tok;
        }
        out_costs[rep] = oracle.used();
        if (out_first_labels) out_first_labels[rep] = first_tok;
        if (out_probe_hits) out_probe_hits[rep] = hit;
    }
}

// Fast mu_r (expected first r-collision time) estimator via OpenMP
double estimate_mu_r_omp(const double* cdf, int32_t V, int32_t r, int32_t reps, uint64_t base_seed) {
    double sum = 0.0;
    #pragma omp parallel for reduction(+:sum) schedule(dynamic, 16)
    for (int32_t rep = 0; rep < reps; ++rep) {
        Oracle oracle(cdf, V, base_seed ^ (static_cast<uint64_t>(rep) * 0x9e3779b97f4a7c15ULL + 7ULL));
        std::unordered_map<int32_t, int32_t> c;
        c.reserve(32);
        first_collision(oracle, r, c);
        sum += static_cast<double>(oracle.used());
    }
    return sum / static_cast<double>(reps);
}

// Fast exact cost evaluation on many prefixes in parallel (1 thread per prefix)
void eval_panel_omp(
    const double* all_cdfs, const int32_t* V_per_ctx, const int64_t* offsets, int32_t n_ctx,
    int32_t k, int32_t bnum, int32_t bden, int32_t B_probe,
    int32_t M, int32_t reps, uint64_t base_seed,
    double* out_means, double* out_probe_hit_rates, double* out_mu_k1
) {
    // 5 arms: 0=iclr_s8, 1=lazy_r1, 2=image_r2, 3=image_rk, 4=adapt(B)
    #pragma omp parallel for schedule(dynamic, 1)
    for (int32_t ctx = 0; ctx < n_ctx; ++ctx) {
        const double* cdf = all_cdfs + offsets[ctx];
        int32_t V = V_per_ctx[ctx];
        // Also estimate mu_{k+1} for LB = max(LW, mu_{k+1})
        double mu_sum = 0.0;
        std::unordered_map<int32_t, int32_t> mc;
        mc.reserve(32);
        int32_t mu_reps = std::max(reps, 256);
        for (int32_t r = 0; r < mu_reps; ++r) {
            Oracle o(cdf, V, base_seed ^ (static_cast<uint64_t>(ctx) * 0x100000001b3ULL) ^ (static_cast<uint64_t>(r) * 0x9e3779b97f4a7c15ULL + 13ULL));
            first_collision(o, k + 1, mc);
            mu_sum += static_cast<double>(o.used());
        }
        out_mu_k1[ctx] = mu_sum / static_cast<double>(mu_reps);

        for (int32_t arm = 0; arm < 5; ++arm) {
            double csum = 0.0;
            int64_t hsum = 0;
            for (int32_t rep = 0; rep < reps; ++rep) {
                // Paired CRN across arms!
                uint64_t sseed = base_seed ^ (static_cast<uint64_t>(ctx) * 0x94d049bb133111ebULL) ^ (static_cast<uint64_t>(rep) * 0x9e3779b97f4a7c15ULL + 1ULL);
                uint64_t mseed = (base_seed + 0xbf58476d1ce4e5b9ULL) ^ (static_cast<uint64_t>(ctx) * 0x517cc1b727220a95ULL) ^ (static_cast<uint64_t>(rep) * 0x2545f4914f6cdd1dULL);
                Oracle oracle(cdf, V, sseed);
                std::mt19937_64 rng(mseed);
                int32_t chosen_r = k;
                if (arm == 4) {
                    if (k >= 2) {
                        bool h = probe_k_collision_le_B(oracle, k, B_probe);
                        hsum += h ? 1 : 0;
                        chosen_r = h ? 1 : k;
                    } else {
                        chosen_r = 1;
                    }
                }
                for (int32_t m = 0; m < M; ++m) {
                    if (arm == 0) cftp_mendo_one(oracle, rng, k, bnum, bden);
                    else if (arm == 1) image_wald_one(oracle, rng, k, bnum, bden, 1);
                    else if (arm == 2) image_wald_one(oracle, rng, k, bnum, bden, (k >= 2 ? 2 : 1));
                    else if (arm == 3) image_wald_one(oracle, rng, k, bnum, bden, k);
                    else image_wald_one(oracle, rng, k, bnum, bden, chosen_r);
                }
                csum += static_cast<double>(oracle.used()) / static_cast<double>(M);
            }
            out_means[ctx * 5 + arm] = csum / static_cast<double>(reps);
            if (arm == 4) out_probe_hit_rates[ctx] = static_cast<double>(hsum) / static_cast<double>(reps);
        }
    }
}

} // extern "C"
