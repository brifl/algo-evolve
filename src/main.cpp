#include "laboratory.hpp"
#ifdef AE_CUDA
#include "cuda/batch.hpp"
#endif

#include <csignal>
#include <iostream>
#include <map>

namespace ae {
void dictionary_service(const Json& physical);
Json control(const Json& vectors, const std::filesystem::path& out, const Json& physical, bool cuda,
             bool development);
void conform(const std::filesystem::path& vectors, bool cuda, const std::filesystem::path& out);
} // namespace ae

int main(int argc, char** argv) {
    try {
        using ae::require;
        require(
            argc >= 2,
            "usage: algo-evolve conform --vectors FILE [--backend reference|cuda]\n"
            "       algo-evolve dictionary --config PRESET --backend reference|cuda (JSON lines)\n"
            "       algo-evolve bench --config PRESET --workload "
            "light|divergent|ring5|ring256|ring4096 --out DIR\n"
            "       algo-evolve control --config PRESET --vectors FILE --out DIR --scope "
            "smoke|development\n"
            "       algo-evolve plan|smoke|run --config FILE [--backend reference|cuda] "
            "[--out DIR]\n       algo-evolve replay --candidate FILE\n       algo-evolve inspect --run "
            "DIR [--format json|text]\n       algo-evolve resume --checkpoint DIR/checkpoints/latest");
        std::string command(argv[1]);
        require(command == "conform" || command == "plan" || command == "smoke" || command == "run" ||
                    command == "replay" || command == "resume" || command == "inspect" ||
                    command == "control" || command == "bench" || command == "dictionary",
                "unknown command " + command);
        std::map<std::string, std::string> options;
        for (int i = 2; i < argc; i += 2) {
            std::string key(argv[i]);
            bool population = command == "run" || command == "resume";
            bool config = command == "plan" || command == "smoke" || command == "run";
            require(
                (key == "--backend" && command != "replay" && command != "inspect") ||
                    (command == "dictionary" && key == "--config") ||
                    (command == "bench" &&
                     (key == "--workload" || key == "--config" || key == "--out")) ||
                    (command == "control" &&
                     (key == "--config" || key == "--vectors" || key == "--out" || key == "--scope")) ||
                    (population && (key == "--pause-after-generations" || key == "--pause-at-work" ||
                                    key == "--sample-delay-ms")) ||
                    (command == "resume" && (key == "--checkpoint" || key == "--batch-cap" ||
                                             key == "--slice-work" || key == "--disk-quota-bytes")) ||
                    (command == "inspect" && (key == "--run" || key == "--select" ||
                                              key == "--episode" || key == "--format")) ||
                    (command == "replay" && key == "--candidate") || (config && key == "--config") ||
                    ((config || command == "conform") && key == "--out") ||
                    (command == "conform" && key == "--vectors"),
                "unknown option " + key);
            require(i + 1 < argc && argv[i + 1][0] != '\0', "missing value for " + key);
            require(options.emplace(key, argv[i + 1]).second, "duplicate option " + key);
        }
        if (command == "run" || command == "resume") {
            std::signal(SIGPIPE, SIG_IGN);
            std::signal(SIGINT, ae::request_pause);
            std::signal(SIGTERM, ae::request_pause);
        }
        if (command == "dictionary") {
            auto preset = ae::resolve_manifest(options.at("--config"), options.at("--backend"), "");
            ae::dictionary_service(preset.at("physical"));
        } else if (command == "bench") {
#ifdef AE_CUDA
            auto preset =
                ae::resolve_manifest(options.at("--config"), options["--backend"], options.at("--out"));
            std::cout << ae::benchmark(preset, options.at("--workload"), options.at("--out")).dump(2)
                      << '\n';
#else
            throw std::runtime_error("benchmark needs CUDA");
#endif
        } else if (command == "control") {
            auto scope = options.at("--scope");
            require(scope == "smoke" || scope == "development", "unknown control scope");
            auto preset =
                ae::resolve_manifest(options.at("--config"), options["--backend"], options.at("--out"));
            auto& p = preset.at("physical");
            std::cout << ae::control(ae::read_json(options.at("--vectors")), options.at("--out"), p,
                                     p.at("backend") == "cuda", scope == "development")
                             .dump(2)
                      << '\n';
        } else if (command == "inspect") {
            require(options.contains("--run"), "inspect requires --run");
            auto report = ae::inspect(options.at("--run"), options);
            auto format = options.contains("--format") ? options.at("--format") : "json";
            require(format == "json" || format == "text", "inspect format requires json or text");
            if (format == "text")
                std::cout << ae::render_inspection(report);
            else
                std::cout << report.dump(2) << '\n';
        } else if (command == "resume") {
            require(options.contains("--checkpoint"), "missing --checkpoint");
            std::cout << ae::resume_population(options.at("--checkpoint"), options).dump(2) << '\n';
        } else if (command == "conform") {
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
                std::cout << ae::run_population(run, founders, options.at("--config"), options).dump(2)
                          << '\n';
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
