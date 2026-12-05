// Literal label-only C++17 implementations of:
//   1. interleaved_image_wald (exact Wald-Stopped with lazy CFTP image & stopped r-collision gate)
//   2. cftp_mendo (ICLR #31517 Section 8 baseline: CFTP proposal + Mendo match-bit gate)
//   3. Fast exact empirical draw generator for plugin / factorial / jackknife evaluators.
// Every sampler observes ONLY int32 labels from Oracle::draw() and independent private PRNG.
#include <algorithm>
#include <cmath>
#include <cstdint>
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

struct CapExceeded {};

class CapOracle {
public:
    CapOracle(const double* cdf, int32_t V, int64_t cap, uint64_t seed)
        : cdf_(cdf), V_(V), cap_(cap), rng_(seed), used_(0) {}

    inline int32_t draw() {
        if (used_ >= cap_) throw CapExceeded{};
        ++used_;
        return sample_cdf(cdf_, V_, rng_);
    }

    int64_t used() const { return used_; }

private:
    const double* cdf_;
    int32_t V_;
    int64_t cap_;
    std::mt19937_64 rng_;
    int64_t used_;
};

// First k-collision: returns winner and fills seen_counts.
static int32_t first_collision(CapOracle& oracle, int32_t k,
                               std::unordered_map<int32_t, int32_t>& counts) {
    counts.clear();
    while (true) {
        int32_t x = oracle.draw();
        int32_t c = ++counts[x];
        if (c == k) return x;
    }
}

// Exact CFTP for integer k >= 1 (matches fractional_power.py::cftp)
static int32_t cftp_exact(CapOracle& oracle, int32_t k) {
    if (k == 1) return oracle.draw();
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(32);
    int32_t def = first_collision(oracle, k, counts);
    std::unordered_map<int32_t, int32_t> exc;
    exc.reserve(counts.size());
    for (const auto& kv : counts) {
        if (kv.first != def) exc[kv.first] = kv.first;
    }
    std::unordered_map<int32_t, int32_t> next_exc;
    next_exc.reserve(32);
    while (!exc.empty()) {
        int32_t winner = first_collision(oracle, k, counts);
        auto it_def = exc.find(winner);
        int32_t new_def = (it_def != exc.end()) ? it_def->second : def;
        next_exc.clear();
        for (const auto& kv : counts) {
            auto it = exc.find(kv.first);
            int32_t mapped = (it != exc.end()) ? it->second : def;
            if (mapped != new_def) {
                next_exc[kv.first] = mapped;
            }
        }
        exc.swap(next_exc);
        def = new_def;
    }
    return def;
}

// Early-stopped r-collision gate for k == 1 (matches early_stopped_wald.py::early_wald)
static bool stop_gate_one(CapOracle& oracle, int32_t x, int32_t rank, int32_t r) {
    if (r == 1) {
        return oracle.draw() == x;
    }
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(32);
    int32_t xhits = 0;
    while (true) {
        int32_t y = oracle.draw();
        if (y == x) {
            ++xhits;
            if (xhits == rank) return true;
        }
        int32_t c = ++counts[y];
        if (c == r) return xhits >= rank;
    }
}

// Exact interleaved_image_wald (matches early_stopped_wald.py::interleaved_image_wald)
// alpha = k + beta_num / beta_den, gate order r >= 1.
static int32_t image_wald_one_draw(CapOracle& oracle, std::mt19937_64& rng,
                                   int32_t k, int32_t beta_num, int32_t beta_den, int32_t r) {
    if (beta_num == 0) {
        return cftp_exact(oracle, k);
    }
    if (k == 1) {
        while (true) {
            int32_t x = oracle.draw();
            int64_t j = 1;
            while (true) {
                int32_t rank = (r == 1) ? 1 : (1 + static_cast<int32_t>(rng() % static_cast<uint64_t>(r)));
                if (stop_gate_one(oracle, x, rank, r)) return x;
                uint64_t den = static_cast<uint64_t>(beta_den) * static_cast<uint64_t>(j);
                if ((rng() % den) < static_cast<uint64_t>(beta_num)) break;
                ++j;
            }
        }
    }
    // k >= 2: lazy CFTP image interleaved with lazy r-collision gate
    std::unordered_map<int32_t, int32_t> seen;
    std::unordered_map<int32_t, int32_t> exc, next_exc;
    std::unordered_set<int32_t> image, possible_accept;
    std::unordered_map<int32_t, int32_t> gate;
    seen.reserve(32); exc.reserve(32); next_exc.reserve(32);
    image.reserve(32); possible_accept.reserve(16); gate.reserve(32);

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
                    if (exc.empty()) {
                        return def;
                    }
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
                    // Intersect possible_accept with updated image
                    for (auto pit = possible_accept.begin(); pit != possible_accept.end(); ) {
                        if (image.find(*pit) == image.end()) {
                            pit = possible_accept.erase(pit);
                        } else {
                            ++pit;
                        }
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
            uint64_t den = static_cast<uint64_t>(beta_den) * static_cast<uint64_t>(j);
            if ((rng() % den) < static_cast<uint64_t>(beta_num)) break;
            ++j;
        }
    }
}

// ICLR #31517 Section 8 baseline: CFTP proposal + Mendo match-bit gate (r = 1)
static int32_t cftp_mendo_one_draw(CapOracle& oracle, std::mt19937_64& rng,
                                   int32_t k, int32_t beta_num, int32_t beta_den) {
    if (beta_num == 0) return cftp_exact(oracle, k);
    while (true) {
        int32_t x = cftp_exact(oracle, k);
        int64_t j = 1;
        while (true) {
            if (oracle.draw() == x) return x;
            uint64_t den = static_cast<uint64_t>(beta_den) * static_cast<uint64_t>(j);
            if ((rng() % den) < static_cast<uint64_t>(beta_num)) break;
            ++j;
        }
    }
}

} // namespace

extern "C" {

int run_image_wald_one(
    const double* cdf, int32_t V, int32_t M, int64_t cap,
    int32_t k, int32_t beta_num, int32_t beta_den, int32_t r,
    uint64_t sseed, uint64_t mseed,
    int64_t* out_used, int32_t* out_labels
) {
    CapOracle oracle(cdf, V, cap, sseed);
    std::mt19937_64 rng(mseed);
    try {
        for (int32_t i = 0; i < M; ++i) {
            int32_t tok = image_wald_one_draw(oracle, rng, k, beta_num, beta_den, r);
            if (out_labels) out_labels[i] = tok;
        }
    } catch (const CapExceeded&) {
        *out_used = oracle.used();
        return 0;
    }
    *out_used = oracle.used();
    return 1;
}

void run_image_wald_batch(
    const double* cdf, int32_t V, int32_t M, int64_t cap,
    int32_t k, int32_t beta_num, int32_t beta_den, int32_t r,
    int32_t reps, const uint64_t* sseeds, const uint64_t* mseeds,
    int32_t* out_complete, int64_t* out_used
) {
    for (int32_t i = 0; i < reps; ++i) {
        out_complete[i] = run_image_wald_one(
            cdf, V, M, cap, k, beta_num, beta_den, r,
            sseeds[i], mseeds[i], &out_used[i], nullptr
        );
    }
}

int run_cftp_mendo_one(
    const double* cdf, int32_t V, int32_t M, int64_t cap,
    int32_t k, int32_t beta_num, int32_t beta_den,
    uint64_t sseed, uint64_t mseed,
    int64_t* out_used, int32_t* out_labels
) {
    CapOracle oracle(cdf, V, cap, sseed);
    std::mt19937_64 rng(mseed);
    try {
        for (int32_t i = 0; i < M; ++i) {
            int32_t tok = cftp_mendo_one_draw(oracle, rng, k, beta_num, beta_den);
            if (out_labels) out_labels[i] = tok;
        }
    } catch (const CapExceeded&) {
        *out_used = oracle.used();
        return 0;
    }
    *out_used = oracle.used();
    return 1;
}

void run_cftp_mendo_batch(
    const double* cdf, int32_t V, int32_t M, int64_t cap,
    int32_t k, int32_t beta_num, int32_t beta_den,
    int32_t reps, const uint64_t* sseeds, const uint64_t* mseeds,
    int32_t* out_complete, int64_t* out_used
) {
    for (int32_t i = 0; i < reps; ++i) {
        out_complete[i] = run_cftp_mendo_one(
            cdf, V, M, cap, k, beta_num, beta_den,
            sseeds[i], mseeds[i], &out_used[i], nullptr
        );
    }
}

// Fast exact Rao-Blackwellized empirical estimators (plugin / factorial / jackknife)
// Given n IID draws from cdf, computes the estimated probability q_hat(top1) for
// M-output joint Binomial mixture evaluation AND fills out_counts for full-support M=1 TV.
void sample_approx_qhat_top1_batch(
    const double* cdf, int32_t V, int32_t n_draws, int32_t top1_tok,
    double alpha, int32_t reps, const uint64_t* sseeds,
    double* out_q_plugin, double* out_q_factor, double* out_q_jk
) {
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(std::min<int32_t>(n_draws, 2048));
    const double dn = static_cast<double>(n_draws);
    const double dn1 = static_cast<double>(std::max(1, n_draws - 1));

    for (int32_t r = 0; r < reps; ++r) {
        std::mt19937_64 rng(sseeds[r]);
        counts.clear();
        for (int32_t i = 0; i < n_draws; ++i) {
            counts[sample_cdf(cdf, V, rng)]++;
        }
        double sum_p = 0.0, sum_f = 0.0, sum_j = 0.0;
        double top_p = 0.0, top_f = 0.0, top_j = 0.0;
        for (const auto& kv : counts) {
            double c = static_cast<double>(kv.second);
            // 1. Plugin
            double wp = std::pow(c, alpha);
            // 2. Factorial bias-corrected (matches natural_frontier.py for alpha=2.75, general alpha=k+b)
            double wf = 0.0;
            if (alpha > 2.0) {
                wf = c * std::max(c - 1.0, 0.0) * std::pow(std::max(c - 0.5, 0.0), alpha - 2.0);
            } else {
                wf = c * std::pow(std::max(c - 0.5, 0.0), alpha - 1.0);
            }
            // 3. Leave-one-out Jackknife
            double wj = wp;
            if (n_draws > 1) {
                double a = c / dn;
                double loo = a * std::pow((c - 1.0) / dn1, alpha) + (1.0 - a) * std::pow(c / dn1, alpha);
                wj = std::max(dn * std::pow(a, alpha) - dn1 * loo, 0.0);
            }
            sum_p += wp; sum_f += wf; sum_j += wj;
            if (kv.first == top1_tok) {
                top_p = wp; top_f = wf; top_j = wj;
            }
        }
        out_q_plugin[r] = (sum_p > 0.0) ? (top_p / sum_p) : 0.0;
        out_q_factor[r] = (sum_f > 0.0) ? (top_f / sum_f) : out_q_plugin[r];
        out_q_jk[r] = (sum_j > 0.0) ? (top_j / sum_j) : out_q_plugin[r];
    }
}

// Computes exact split-sample M=1 Rao-Blackwellized sign-witness lower bound on full-support TV
// for plugin / factorial / jackknife (zero upward bias from finite R!).
// Phase 1 (R1 reps): accumulate average q_hat(i) for i in 0..V-1 to freeze sign mask S = {i: mean_qhat(i) > q_true(i)}
// Phase 2 (R2 reps): evaluate fresh unbiased X_r = sum_{i in S} q_hat_r(i) - q_true(S).
void eval_m1_approx_tv_split(
    const double* cdf, const double* q_true, int32_t V, int32_t n_draws,
    double alpha, int32_t R1, int32_t R2,
    const uint64_t* seeds1, const uint64_t* seeds2,
    double* out_mean_lb, double* out_se_lb  // arrays of length 3: [plugin, factor, jk]
) {
    std::vector<double> acc_p(V, 0.0), acc_f(V, 0.0), acc_j(V, 0.0);
    std::unordered_map<int32_t, int32_t> counts;
    counts.reserve(std::min<int32_t>(n_draws, 4096));
    const double dn = static_cast<double>(n_draws);
    const double dn1 = static_cast<double>(std::max(1, n_draws - 1));

    auto compute_weights = [&](std::vector<std::pair<int32_t, double>>& wp_v,
                               std::vector<std::pair<int32_t, double>>& wf_v,
                               std::vector<std::pair<int32_t, double>>& wj_v) {
        wp_v.clear(); wf_v.clear(); wj_v.clear();
        double sp = 0.0, sf = 0.0, sj = 0.0;
        for (const auto& kv : counts) {
            double c = static_cast<double>(kv.second);
            double wp = std::pow(c, alpha);
            double wf = (alpha > 2.0)
                ? (c * std::max(c - 1.0, 0.0) * std::pow(std::max(c - 0.5, 0.0), alpha - 2.0))
                : (c * std::pow(std::max(c - 0.5, 0.0), alpha - 1.0));
            double wj = wp;
            if (n_draws > 1) {
                double a = c / dn;
                double loo = a * std::pow((c - 1.0) / dn1, alpha) + (1.0 - a) * std::pow(c / dn1, alpha);
                wj = std::max(dn * std::pow(a, alpha) - dn1 * loo, 0.0);
            }
            sp += wp; sf += wf; sj += wj;
            wp_v.emplace_back(kv.first, wp);
            wf_v.emplace_back(kv.first, wf);
            wj_v.emplace_back(kv.first, wj);
        }
        if (sf <= 0.0) { wf_v = wp_v; sf = sp; }
        if (sj <= 0.0) { wj_v = wp_v; sj = sp; }
        double inv_p = 1.0 / sp, inv_f = 1.0 / sf, inv_j = 1.0 / sj;
        for (auto& kv : wp_v) kv.second *= inv_p;
        for (auto& kv : wf_v) kv.second *= inv_f;
        for (auto& kv : wj_v) kv.second *= inv_j;
    };

    std::vector<std::pair<int32_t, double>> wp_v, wf_v, wj_v;
    wp_v.reserve(1024); wf_v.reserve(1024); wj_v.reserve(1024);

    // Phase 1: build frozen sign witnesses on R1 independent draws
    for (int32_t r = 0; r < R1; ++r) {
        std::mt19937_64 rng(seeds1[r]);
        counts.clear();
        for (int32_t i = 0; i < n_draws; ++i) counts[sample_cdf(cdf, V, rng)]++;
        compute_weights(wp_v, wf_v, wj_v);
        for (const auto& kv : wp_v) acc_p[kv.first] += kv.second;
        for (const auto& kv : wf_v) acc_f[kv.first] += kv.second;
        for (const auto& kv : wj_v) acc_j[kv.first] += kv.second;
    }

    std::vector<uint8_t> Sp(V, 0), Sf(V, 0), Sj(V, 0);
    double qp_S = 0.0, qf_S = 0.0, qj_S = 0.0;
    const double invR1 = 1.0 / static_cast<double>(R1);
    for (int32_t i = 0; i < V; ++i) {
        if (acc_p[i] * invR1 > q_true[i]) { Sp[i] = 1; qp_S += q_true[i]; }
        if (acc_f[i] * invR1 > q_true[i]) { Sf[i] = 1; qf_S += q_true[i]; }
        if (acc_j[i] * invR1 > q_true[i]) { Sj[i] = 1; qj_S += q_true[i]; }
    }

    // Phase 2: evaluate strictly unbiased lower bound on R2 fresh independent draws
    double s1[3] = {0.0, 0.0, 0.0};
    double s2[3] = {0.0, 0.0, 0.0};
    for (int32_t r = 0; r < R2; ++r) {
        std::mt19937_64 rng(seeds2[r]);
        counts.clear();
        for (int32_t i = 0; i < n_draws; ++i) counts[sample_cdf(cdf, V, rng)]++;
        compute_weights(wp_v, wf_v, wj_v);
        double xp = -qp_S, xf = -qf_S, xj = -qj_S;
        for (const auto& kv : wp_v) if (Sp[kv.first]) xp += kv.second;
        for (const auto& kv : wf_v) if (Sf[kv.first]) xf += kv.second;
        for (const auto& kv : wj_v) if (Sj[kv.first]) xj += kv.second;
        double xs[3] = {xp, xf, xj};
        for (int m = 0; m < 3; ++m) {
            s1[m] += xs[m];
            s2[m] += xs[m] * xs[m];
        }
    }
    const double dR2 = static_cast<double>(R2);
    for (int m = 0; m < 3; ++m) {
        double mu = s1[m] / dR2;
        double var = std::max(0.0, (s2[m] / dR2) - mu * mu);
        out_mean_lb[m] = mu;
        out_se_lb[m] = std::sqrt(var / dR2);
    }
}

} // extern "C"
