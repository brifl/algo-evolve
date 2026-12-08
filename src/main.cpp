#include "manifest.hpp"

#include <iostream>
#include <map>

namespace ae {
void conform(const std::filesystem::path& vectors);
}

int main(int argc, char** argv) {
    try {
        using ae::require;
        require(argc >= 2, "usage: algo-evolve conform --vectors FILE [--backend reference]\n"
                           "       algo-evolve plan --config FILE [--backend reference] [--out DIR]");
        std::string command(argv[1]);
        require(command == "conform" || command == "plan", "unknown command " + command);
        std::map<std::string, std::string> options;
        for (int i = 2; i < argc; i += 2) {
            std::string key(argv[i]);
            require(key == "--backend" || (command == "plan" && (key == "--config" || key == "--out")) ||
                        (command == "conform" && key == "--vectors"),
                    "unknown option " + key);
            require(i + 1 < argc && argv[i + 1][0] != '\0', "missing value for " + key);
            require(options.emplace(key, argv[i + 1]).second, "duplicate option " + key);
        }
        if (command == "conform") {
            require(options.contains("--vectors"), "missing --vectors");
            require(!options.contains("--backend") || options.at("--backend") == "reference",
                    "this build supports backend reference");
            ae::conform(options.at("--vectors"));
        } else {
            require(options.contains("--config"), "missing --config");
            std::cout << ae::resolve_manifest(options.at("--config"), options["--backend"],
                                              options["--out"])
                             .dump(2)
                      << '\n';
        }
        return 0;
    } catch (const std::exception& e) {
        std::cerr << "FAIL " << e.what() << '\n';
        return 1;
    }
}
