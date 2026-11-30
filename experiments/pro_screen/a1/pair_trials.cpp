// Scalar sample-only pairing. The Python driver supplies tickets to the
// simulated oracles; the matching loop only receives their integer labels.
#include <cstdint>
#include <iostream>
#include <random>
#include <vector>

class Oracle {
public:
    Oracle(std::uint64_t seed, std::vector<int> tickets)
        : engine_(seed), tickets_(std::move(tickets)), index_(0, tickets_.size() - 1) {}

    int draw() { return tickets_[index_(engine_)]; }

private:
    std::mt19937_64 engine_;
    std::vector<int> tickets_;
    std::uniform_int_distribution<std::size_t> index_;
};

std::vector<int> read_tickets() {
    std::size_t count;
    std::cin >> count;
    std::vector<int> tickets(count);
    for (int& label : tickets) std::cin >> label;
    return tickets;
}

int main() {
    std::size_t repeats;
    std::uint64_t p_seed, q_seed;
    if (!(std::cin >> repeats >> p_seed >> q_seed)) return 1;
    Oracle p(p_seed, read_tickets());
    Oracle q(q_seed, read_tickets());
    for (std::size_t trial = 0; trial < repeats; ++trial) {
        std::uint64_t attempts = 0;
        while (true) {
            const int x = p.draw();
            const int y = q.draw();
            ++attempts;
            if (x == y) {
                std::cout << x << ' ' << attempts << '\n';
                break;
            }
        }
    }
}
