// Offline analysis of the four archived Checkpoint 3 replicates, in logical order.
// Run with the uncompressed generation JSONL on stdin. No simulator hooks are installed.
#include "laboratory.hpp"
#include <iostream>

using namespace ae;

namespace {
using Responses = std::array<Json, 8>;

bool binary(const Json& response) {
    return response == 0 || response == 1;
}

void audit() {
    FounderSet founders;
    auto run = resolve_manifest("configs/empty-desktop.json", "reference", "", &founders);
    auto settings = laboratory(run, founders);
    std::map<std::string, Count> counts;
    std::vector<Responses> prior;
    std::vector<lab::Score> prior_scores;
    std::vector<std::string> prior_hashes;
    auto observe = [&](Word rep, Word generation, const Generation& population) {
        std::string line;
        require(bool(std::getline(std::cin, line)), "missing archive record");
        auto record = Json::parse(line);
        require(record.at("replicate") == rep && record.at("generation") == generation &&
                    record.at("slots").size() == settings.population, "archive layout mismatch");
        std::vector<Responses> responses(settings.population);
        std::vector<std::string> hashes(settings.population);
        for (Word slot = 0; slot < settings.population; ++slot) {
            const auto& row = record.at("slots").at(slot);
            auto program = candidate(settings, population.material.at(slot), {rep, generation, slot});
            auto result = replay(program);
            hashes[slot] = program.at("sha256");
            require(row.at("id") == program.at("id") && row.at("sha256") == hashes[slot] &&
                        row.at("score") == result.at("score"), "candidate or score mismatch");
            auto& outputs = responses[slot];
            for (const auto& e : result.at("episodes")) {
                auto c = e.at("case").get<std::array<Word, 3>>();
                outputs.at(4 * c[0] + 2 * c[1] + c[2]) = Json::array({e.at("status"), e.at("output")});
            }
            // Case index is 4*a + 2*b + q. Flip only the requested earlier bit.
            for (unsigned low : {0u, 2u, 1u, 5u}) {
                const auto& a = outputs[low];
                const auto& b = outputs[low + (low % 2 == 0 ? 4 : 2)];
                if (a.at(0) != "COMPLETE" || b.at(0) != "COMPLETE" ||
                    !binary(a.at(1)) || !binary(b.at(1))) {
                    ++counts["invalid_pairs"];
                    continue;
                }
                ++counts["valid_pairs"];
                counts["answer_changed"] += a.at(1) != b.at(1);
                counts["both_correct"] += a.at(1) == 0 && b.at(1) == 1;
            }
            if (slot == record.at("best_slot")) {
                ++counts["winners"];
                bool zero = true;
                for (const auto& response : outputs) {
                    zero &= response.at(0) == "COMPLETE" && response.at(1) == 0;
                }
                counts["always_zero_winners"] += zero;
                if (generation + 1 == settings.generations) {
                    const auto& main = program.at("material").at("main");
                    counts["final_winners_out_end"] += main.size() >= 2 &&
                        main.at(0).at(0) == "OUT" && main.at(1).at(0) == "END";
                }
            }
            if (generation == 0) {
                continue;
            }
            const auto& birth = population.receipts.at(slot);
            auto parent = birth.parent;
            require(row.at("parent_id") == Json::array({rep, generation - 1, parent}) &&
                        row.at("parent_sha256") == prior_hashes.at(parent) &&
                        row.at("op") == edit_name(birth.edit.op) &&
                        row.at("result") == result_name(birth.result), "birth mismatch");
            ++counts[result_name(birth.result)];
            if (birth.result != lab::Result::Applied) {
                continue;
            }
            const auto& x = population.scores.at(slot);
            const auto& p = prior_scores.at(parent);
            bool same = outputs == prior.at(parent);
            counts["different_bytes"] += hashes[slot] != prior_hashes[parent];
            counts["more_correct"] += x.correct > p.correct;
            counts["less_correct"] += x.correct < p.correct;
            counts["same_responses"] += same;
            counts["same_responses_less_work"] += same && x.work < p.work;
            counts["same_responses_equal_work_smaller"] += same && x.work == p.work && x.bytes < p.bytes;
            counts["higher_rank"] += lab::compare(x, p) < 0;
            counts["higher_rank_delete"] += lab::compare(x, p) < 0 && birth.edit.op == lab::Edit::Delete;
            if (birth.edit.op == lab::Edit::Factor) {
                ++counts["factored"];
                counts["same_responses_work_plus_12_bytes"] +=
                    same && x.work == p.work && x.bytes == p.bytes + 12;
            }
        }
        prior = std::move(responses);
        prior_scores = population.scores;
        prior_hashes = std::move(hashes);
    };
    generations(settings, founders, run.at("physical"), {}, observe, [](const Json&) {});
    require(std::cin.peek() == std::char_traits<char>::eof(), "unexpected archive tail");
    std::cout << Json(counts).dump(2) << '\n';
}
} // namespace

int main() {
    try {
        audit();
    } catch (const std::exception& e) {
        std::cerr << "FAIL " << e.what() << '\n';
        return 1;
    }
}
