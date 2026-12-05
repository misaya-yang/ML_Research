
// Exact real-label RC-batch(F, smallest-|E|-first ties newest-first) C++17 OpenMP engine
// Matches mainline/box_20261205/data/theory_alpha12/upper/batch/PREREG.md verbatim.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <omp.h>
#include <queue>
#include <random>
#include <unordered_map>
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

struct BufEntry {
    int32_t label;
    uint64_t seq;
    std::vector<int32_t> tags;
    bool contains(int32_t x) const {
        for (int32_t t : tags) if (t == x) return true;
        return false;
    }
};

class ExactRCBuffer {
public:
    uint64_t next_seq = 1;
    size_t total_entries = 0;
    size_t max_entries = 100000;
    uint64_t dropped_cap = 0;
    std::unordered_map<int32_t, std::vector<std::pair<int32_t, uint64_t>>> b1_stacks;
    std::priority_queue<std::pair<uint64_t, int32_t>> b1_heap;
    std::vector<std::vector<BufEntry>> bge2;

    void clear() {
        next_seq = 1;
        total_entries = 0;
        dropped_cap = 0;
        b1_stacks.clear();
        while (!b1_heap.empty()) b1_heap.pop();
        for (auto& v : bge2) v.clear();
    }

    void push(int32_t label, std::vector<int32_t>&& tags) {
        if (total_entries >= max_entries) { ++dropped_cap; return; }
        ++total_entries;
        uint64_t seq = next_seq++;
        size_t sz = tags.size();
        if (sz == 1) {
            int32_t f = tags[0];
            b1_stacks[f].push_back({label, seq});
            b1_heap.push({seq, f});
        } else {
            if (bge2.size() <= sz) bge2.resize(sz + 1);
            bge2[sz].push_back(BufEntry{label, seq, std::move(tags)});
        }
    }

    bool pop_for(int32_t x, int32_t& out_label, std::vector<int32_t>& out_tags) {
        std::pair<uint64_t, int32_t> held = {0, -1};
        bool has_held = false;
        while (!b1_heap.empty()) {
            auto top = b1_heap.top();
            b1_heap.pop();
            auto it = b1_stacks.find(top.second);
            if (it == b1_stacks.end() || it->second.empty() || it->second.back().second != top.first) {
                continue;
            }
            if (top.second == x) {
                if (!has_held) { held = top; has_held = true; }
                continue;
            }
            auto item = it->second.back();
            it->second.pop_back();
            if (!it->second.empty()) {
                b1_heap.push({it->second.back().second, top.second});
            }
            if (has_held) b1_heap.push(held);
            out_label = item.first;
            out_tags.assign(1, top.second);
            --total_entries;
            return true;
        }
        if (has_held) b1_heap.push(held);

        for (size_t sz = 2; sz < bge2.size(); ++sz) {
            auto& vec = bge2[sz];
            for (int64_t i = static_cast<int64_t>(vec.size()) - 1; i >= 0; --i) {
                if (!vec[i].contains(x)) {
                    out_label = vec[i].label;
                    out_tags = std::move(vec[i].tags);
                    vec.erase(vec.begin() + i);
                    --total_entries;
                    return true;
                }
            }
        }
        return false;
    }
};

struct BatchStats {
    int64_t fresh_draws;
    int64_t em_draws;
    int64_t savings;
};

static BatchStats run_rc_batch_one(
    const double* cdf, int32_t V, int32_t M,
    int32_t k, int32_t bnum, int32_t bden, int32_t F_fresh,
    uint64_t seed, int32_t* out_labels
) {
    std::mt19937_64 rng(seed);
    ExactRCBuffer buf;
    std::vector<std::pair<int32_t, std::vector<int32_t>>> deferred;
    deferred.reserve(64);
    std::vector<int32_t> tmp_tags;
    tmp_tags.reserve(16);

    int64_t fresh = 0;
    int64_t em = 0;
    int64_t savings = 0;
    const int32_t kk = k - 1;

    auto flush_deferred = [&]() {
        for (auto& kv : deferred) {
            buf.push(kv.first, std::move(kv.second));
        }
        deferred.clear();
    };

    for (int32_t m = 0; m < M; ++m) {
        while (true) {
            int32_t x = sample_cdf(cdf, V, rng);
            ++fresh;
            ++em;
            int32_t toss = 0;
            bool ok = true;

            auto check_x = [&]() -> bool {
                ++toss;
                ++em;
                int32_t s_lbl = -1;
                bool use_buf = (toss > F_fresh) && buf.pop_for(x, s_lbl, tmp_tags);
                if (!use_buf) {
                    int32_t w = sample_cdf(cdf, V, rng);
                    ++fresh;
                    if (w == x) return true;
                    deferred.push_back({w, std::vector<int32_t>{x}});
                    return false;
                } else {
                    if (s_lbl == x) {
                        int32_t w = sample_cdf(cdf, V, rng);
                        ++fresh;
                        bool w_in_E = false;
                        for (int32_t t : tmp_tags) if (t == w) { w_in_E = true; break; }
                        if (!w_in_E) {
                            deferred.push_back({w, std::move(tmp_tags)});
                            return true;
                        }
                        return false;
                    } else {
                        ++savings;
                        tmp_tags.push_back(x);
                        deferred.push_back({s_lbl, std::move(tmp_tags)});
                        return false;
                    }
                }
            };

            for (int32_t c = 0; c < kk; ++c) {
                if (!check_x()) { ok = false; break; }
            }
            if (!ok) {
                flush_deferred();
                continue;
            }
            if (bnum == 0) {
                flush_deferred();
                if (out_labels) out_labels[m] = x;
                break;
            }
            int64_t j = 1;
            bool accepted = false;
            while (true) {
                if (check_x()) { accepted = true; break; }
                uint64_t den = static_cast<uint64_t>(bden) * static_cast<uint64_t>(j);
                if ((rng() % den) < static_cast<uint64_t>(bnum)) break;
                ++j;
            }
            flush_deferred();
            if (accepted) {
                if (out_labels) out_labels[m] = x;
                break;
            }
        }
    }
    return BatchStats{fresh, em, savings};
}

} // namespace

extern "C" {

void rc_exact_chi2_omp(
    const double* cdf, int32_t V, int32_t M,
    int32_t k, int32_t bnum, int32_t bden, int32_t F_fresh,
    int32_t R_batches, uint64_t base_seed,
    int32_t* out_labels, int64_t* out_fresh, int64_t* out_savings
) {
    #pragma omp parallel for schedule(dynamic, 64)
    for (int32_t r = 0; r < R_batches; ++r) {
        uint64_t s = base_seed ^ (static_cast<uint64_t>(r) * 0x9e3779b97f4a7c15ULL + 17ULL);
        BatchStats st = run_rc_batch_one(cdf, V, M, k, bnum, bden, F_fresh, s, out_labels + static_cast<int64_t>(r) * M);
        if (out_fresh) out_fresh[r] = st.fresh_draws;
        if (out_savings) out_savings[r] = st.savings;
    }
}

void rc_eval_panel_omp(
    const double* all_cdfs, const int32_t* V_per_ctx, const int64_t* offsets, int32_t n_ctx,
    int32_t M, int32_t k, int32_t bnum, int32_t bden, int32_t F_fresh,
    int32_t n_batches, uint64_t base_seed,
    double* out_fresh_per_out, double* out_em_per_out, double* out_savings_per_out
) {
    #pragma omp parallel for schedule(dynamic, 1)
    for (int32_t ctx = 0; ctx < n_ctx; ++ctx) {
        const double* cdf = all_cdfs + offsets[ctx];
        int32_t V = V_per_ctx[ctx];
        double sf = 0.0, se = 0.0, ss = 0.0;
        for (int32_t b = 0; b < n_batches; ++b) {
            uint64_t seed = base_seed ^ (static_cast<uint64_t>(ctx) * 0x94d049bb133111ebULL) ^ (static_cast<uint64_t>(b) * 0x9e3779b97f4a7c15ULL + 3ULL);
            BatchStats st = run_rc_batch_one(cdf, V, M, k, bnum, bden, F_fresh, seed, nullptr);
            sf += static_cast<double>(st.fresh_draws) / static_cast<double>(M);
            se += static_cast<double>(st.em_draws) / static_cast<double>(M);
            ss += static_cast<double>(st.savings) / static_cast<double>(M);
        }
        out_fresh_per_out[ctx] = sf / static_cast<double>(n_batches);
        out_em_per_out[ctx] = se / static_cast<double>(n_batches);
        out_savings_per_out[ctx] = ss / static_cast<double>(n_batches);
    }
}

} // extern "C"
