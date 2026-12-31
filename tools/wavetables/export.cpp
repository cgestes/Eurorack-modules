// Export only these seven built-ins from a little-endian Tabasseur build.
#include "tabasseur/tabasseur_wavetable.hpp"
#include <bit>
#include <filesystem>
#include <fstream>
#include <set>
#include <string>

int main(int argc, char **argv) {
    static_assert(std::endian::native == std::endian::little && sizeof(float) == 4);
    if (argc != 2) return 1;
    using namespace tabasseur;
    Wavetable::wantVitalSpectral = false;
    std::set<std::string> names{"Tanh Body", "Climbing Band", "Chirp Fold",
                                "CZ Resonance", "Drawbars", "Sine Burst", "Saw Teeth"};
    std::filesystem::create_directories(argv[1]);
    for (int i = 0; i < builtinCount(); ++i) {
        const std::string name = builtinName(i);
        if (!names.erase(name)) continue;
        const auto t = buildBuiltin(i);
        if (!t || t->frameCount != 65 || t->levelSize(0) != 2048 ||
            t->levels[0].size() != 65 * 2048) return 2;
        std::ofstream out(std::filesystem::path(argv[1]) / (name + ".f32"), std::ios::binary);
        out.write(reinterpret_cast<const char *>(t->levels[0].data()), 65 * 2048 * sizeof(float));
        out.close();
        if (!out) return 3;
    }
    return names.empty() ? 0 : 4;
}
