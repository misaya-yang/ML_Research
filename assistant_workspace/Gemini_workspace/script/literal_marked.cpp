// Literal label-only universally exact raw-pilot marked-packet sampler.
// The sampler ONLY observes int32 labels returned by Oracle::draw() and its own
// independent private PRNG; it never accesses probabilities, CDFs, or vocabulary size.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <deque>
#include <queue>
#include <random>
#include <unordered_map>
#include <vector>

namespace {

inline double u01(std::mt19937_64& rng) {
    return static_cast<double>(rng() >> 11) * (1.0 / 9007199254740992.0);
}

inline double exp1(std::mt19937_64& rng) {
    // 1.0 - u01(rng) is strictly in (0, 1], preventing log(0).
    return -std::log(1.0 - u01(rng));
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

static double est_z_alpha_jackknife(const std::vector<int32_t>& x_pil, double alpha) {
    const int K = static_cast<int>(x_pil.size());
    if (K < 4) return 0.5;
    std::unordered_map<int32_t, int> c_all, c1, c2;
    c_all.reserve(K);
    c1.reserve(K / 2);
    c2.reserve(K - K / 2);
    const int half = K / 2;
    for (int i = 0; i < K; ++i) {
        c_all[x_pil[i]]++;
        if (i < half) c1[x_pil[i]]++;
        else c2[x_pil[i]]++;
    }
    auto sum_pow = [alpha](const std::unordered_map<int32_t, int>& m, double denom) {
        double s = 0.0;
        for (const auto& kv : m) {
            s += std::pow(static_cast<double>(kv.second) / denom, alpha);
        }
        return s;
    };
    double z_full = sum_pow(c_all, static_cast<double>(K));
    double z_half = 0.5 * (sum_pow(c1, static_cast<double>(half)) +
                           sum_pow(c2, static_cast<double>(K - half)));
    double z_est = 2.0 * z_full - z_half;
    return std::max(0.05, z_est);
}

struct Ticket {
    int32_t x;
    bool is_long;
    int32_t slot;
};

struct ActiveEntry {
    bool is_long;
    int32_t slot;
    double beg;
};

struct Expiry {
    double deadline;
    int32_t slot;
    int32_t x;
    bool operator>(const Expiry& o) const {
        if (deadline != o.deadline) return deadline > o.deadline;
        return slot > o.slot;
    }
};

static void mendo_serial(BlockOracle& oracle, std::mt19937_64& rng, int32_t need,
                         double beta, std::vector<int32_t>& out) {
    int32_t got = 0;
    while (got < need) {
        int32_t x = oracle.draw();
        int64_t j = 1;
        while (true) {
            int32_t y = oracle.draw();
            if (y == x) {
                out.push_back(x);
                ++got;
                break;
            }
            if (u01(rng) < beta / static_cast<double>(j)) {
                break;
            }
            ++j;
        }
    }
}

static int32_t mark_packet(const std::vector<Ticket>& jobs, BlockOracle& oracle,
                           std::mt19937_64& rng, double L, double beta,
                           int32_t need, std::vector<int32_t>& out) {
    if (jobs.empty() || need <= 0) return 0;

    std::unordered_map<int32_t, std::deque<std::pair<bool, int32_t>>> pending;
    pending.reserve(jobs.size() / 2 + 16);
    std::vector<int32_t> ordered;
    ordered.reserve(jobs.size());
    for (const auto& t : jobs) {
        pending[t.x].emplace_back(t.is_long, t.slot);
        ordered.push_back(t.slot);
    }
    // Jobs are appended in increasing slot order already.

    std::unordered_map<int32_t, ActiveEntry> active;
    active.reserve(pending.size() + 16);
    std::priority_queue<Expiry, std::vector<Expiry>, std::greater<Expiry>> expiries;

    const double inv_beta = 1.0 / beta;
    const double inv_1mb = 1.0 / (1.0 - beta);

    auto start_label = [&](int32_t x, double at) {
        auto it = pending.find(x);
        if (it == pending.end() || it->second.empty()) {
            active.erase(x);
            return;
        }
        auto front = it->second.front();
        it->second.pop_front();
        double u = 1.0 - u01(rng); // strictly in (0, 1]
        double dt = front.first ? (L / std::pow(u, inv_beta)) : (L * std::pow(u, inv_1mb));
        active[x] = ActiveEntry{front.first, front.second, at};
        expiries.push(Expiry{at + dt, front.second, x});
    };

    std::unordered_map<int32_t, int32_t> resolved;
    resolved.reserve(jobs.size() + 16);
    size_t cursor = 0;
    int32_t taken = 0;

    auto resolve = [&](int32_t x, int32_t slot, bool yes) -> bool {
        resolved[slot] = yes ? x : -1;
        while (cursor < ordered.size()) {
            auto rit = resolved.find(ordered[cursor]);
            if (rit == resolved.end()) break;
            int32_t val = rit->second;
            resolved.erase(rit);
            ++cursor;
            if (val >= 0) {
                out.push_back(val);
                ++taken;
                if (taken == need) return true;
            }
        }
        return false;
    };

    for (const auto& kv : pending) {
        start_label(kv.first, 0.0);
    }

    double at = 0.0;
    while (!active.empty()) {
        double nt = at + exp1(rng);
        while (!expiries.empty() && expiries.top().deadline < nt) {
            Expiry e = expiries.top();
            expiries.pop();
            auto ait = active.find(e.x);
            if (ait == active.end() || ait->second.slot != e.slot) {
                continue;
            }
            bool is_long = ait->second.is_long;
            if (resolve(e.x, e.slot, !is_long)) {
                return taken;
            }
            start_label(e.x, e.deadline);
        }
        if (active.empty()) {
            break; // Next clock is free; do not query oracle.
        }
        int32_t x = oracle.draw();
        at = nt;
        auto ait = active.find(x);
        if (ait != active.end()) {
            bool is_long = ait->second.is_long;
            int32_t slot = ait->second.slot;
            double beg = ait->second.beg;
            bool yes = is_long && (at - beg >= L);
            if (resolve(x, slot, yes)) {
                return taken;
            }
            start_label(x, at);
        }
    }
    return taken;
}

} // namespace

extern "C" {

// Runs one complete literal label-only attempt of raw-pilot adaptive marked-packet sampling.
// Returns 1 if M exact outputs were delivered within physical_cap, 0 if cap exceeded.
// Writes paid draws to *out_paid, logical used draws to *out_used.
// If out_labels != nullptr and completed, writes the M ordered outputs to out_labels[0..M-1].
int run_raw_pilot_marked_one(
    const double* cdf,
    int32_t V,
    int32_t M,
    int64_t physical_cap,
    int32_t prefetch,
    double beta,
    double L,
    int32_t K_pilot,
    double buf,
    int32_t tail_switch,
    uint64_t source_seed,
    uint64_t method_seed,
    int64_t* out_paid,
    int64_t* out_used,
    int32_t* out_labels
) {
    BlockOracle oracle(cdf, V, physical_cap, prefetch, source_seed);
    std::mt19937_64 rng(method_seed);
    std::vector<int32_t> out;
    out.reserve(M);

    try {
        double p_acc_est = 0.5;
        if (K_pilot > 0) {
            std::vector<int32_t> x_pil;
            x_pil.reserve(K_pilot);
            for (int32_t i = 0; i < K_pilot; ++i) {
                x_pil.push_back(oracle.draw());
            }
            double z_est = est_z_alpha_jackknife(x_pil, 1.0 + beta);
            double D = std::tgamma(1.0 - beta) * (1.0 - beta) * std::pow(L, beta) / (L + 1.0 - beta);
            p_acc_est = std::min(0.95, std::max(0.02, D * z_est));
            // x_pil is discarded; subsequent draws are fresh and independent.
        }
        const double w_long = (1.0 - beta) / (L + 1.0 - beta);
        int64_t J_next = static_cast<int64_t>(std::ceil(static_cast<double>(M) * (1.0 + buf) / p_acc_est));

        while (static_cast<int32_t>(out.size()) < M) {
            int32_t need = M - static_cast<int32_t>(out.size());
            if (need <= tail_switch) {
                mendo_serial(oracle, rng, need, beta, out);
                break;
            }
            int64_t J = std::min<int64_t>(std::max<int64_t>(64, J_next), 10LL * need);
            std::vector<Ticket> jobs;
            jobs.reserve(static_cast<size_t>(J));
            for (int32_t slot = 0; slot < static_cast<int32_t>(J); ++slot) {
                if (u01(rng) < w_long) {
                    int32_t x = oracle.draw();
                    jobs.push_back(Ticket{x, true, slot});
                } else {
                    int32_t x = oracle.draw();
                    int32_t y = oracle.draw();
                    if (x == y) {
                        jobs.push_back(Ticket{x, false, slot});
                    }
                }
            }
            int32_t taken = mark_packet(jobs, oracle, rng, L, beta, need, out);
            int32_t rem = M - static_cast<int32_t>(out.size());
            if (rem > 0) {
                double p_obs = static_cast<double>(std::max(1, taken)) / static_cast<double>(J);
                J_next = static_cast<int64_t>(std::ceil(static_cast<double>(rem) * (1.0 + buf) / p_obs));
            }
        }
    } catch (const CapExceeded&) {
        *out_paid = oracle.paid();
        *out_used = oracle.used();
        return 0;
    }

    *out_paid = oracle.paid();
    *out_used = oracle.used();
    if (out_labels != nullptr) {
        for (int32_t i = 0; i < M; ++i) {
            out_labels[i] = out[i];
        }
    }
    return 1;
}

// Batch runner for speed (avoids per-call ctypes overhead).
void run_raw_pilot_marked_batch(
    const double* cdf,
    int32_t V,
    int32_t M,
    int64_t physical_cap,
    int32_t prefetch,
    double beta,
    double L,
    int32_t K_pilot,
    double buf,
    int32_t tail_switch,
    int32_t reps,
    const uint64_t* source_seeds,
    const uint64_t* method_seeds,
    int32_t* out_complete,
    int64_t* out_paid,
    int64_t* out_used
) {
    for (int32_t r = 0; r < reps; ++r) {
        out_complete[r] = run_raw_pilot_marked_one(
            cdf, V, M, physical_cap, prefetch, beta, L, K_pilot, buf, tail_switch,
            source_seeds[r], method_seeds[r], &out_paid[r], &out_used[r], nullptr
        );
    }
}

} // extern "C"
