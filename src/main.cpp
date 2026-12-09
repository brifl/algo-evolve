#include "laboratory.hpp"
#ifdef AE_CUDA
#include "cuda/batch.hpp"
#endif

#include <iostream>
#include <map>

namespace ae {
void conform(const std::filesystem::path& vectors, bool cuda, const std::filesystem::path& out);
}

int main(int argc, char** argv) {
    try {
        using ae::require;
        require(argc >= 2, "usage: algo-evolve conform --vectors FILE [--backend reference|cuda]\n"
                           "       algo-evolve plan|smoke|run --config FILE [--backend reference|cuda] "
                           "[--out DIR]\n       algo-evolve replay --candidate FILE");
        std::string command(argv[1]);
        require(command == "conform" || command == "plan" || command == "smoke" || command == "run" ||
                    command == "replay",
                "unknown command " + command);
        std::map<std::string, std::string> options;
        for (int i = 2; i < argc; i += 2) {
            std::string key(argv[i]);
            require(key == "--backend" || (command == "replay" && key == "--candidate") ||
                        (command != "replay" && key == "--out") ||
                        (command != "replay" && command != "conform" && key == "--config") ||
                        (command == "conform" && key == "--vectors"),
                    "unknown option " + key);
            require(i + 1 < argc && argv[i + 1][0] != '\0', "missing value for " + key);
            require(options.emplace(key, argv[i + 1]).second, "duplicate option " + key);
        }
        if (command == "conform") {
            require(options.contains("--vectors"), "missing --vectors");
            auto backend = options.contains("--backend") ? options.at("--backend") : "reference";
            require(backend == "reference" || backend == "cuda", "unknown backend " + backend);
            ae::conform(options.at("--vectors"), backend == "cuda", options["--out"]);
        } else if (command == "replay") {
            require(options.contains("--candidate") && !options.contains("--backend"),
                    "replay requires --candidate FILE");
            std::cout << ae::replay(ae::read_json(options.at("--candidate"))).dump(2) << '\n';
        } else {
            require(options.contains("--config"), "missing --config");
            ae::FounderSet founders;
            auto run = ae::resolve_manifest(options.at("--config"), options["--backend"],
                                            options["--out"], &founders);
            bool cuda = run.at("physical").at("backend") == "cuda";
            if (command == "run") {
                std::cout << ae::run_population(run, founders, options.at("--config")).dump(2) << '\n';
                return 0;
            }
            require(command == "plan" || cuda, "smoke requires the CUDA backend");
#ifdef AE_CUDA
            if (cuda) {
                run = ae::cuda_workload(std::move(run), founders, options.at("--config"),
                                        command == "smoke");
            }
#endif
            std::cout << run.dump(2) << '\n';
        }
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "FAIL " << e.what() << '\n';
        return 1;
    }
}
