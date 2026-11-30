#include <cstdlib>
#include <vector>

#include <fmt/format.h>
#include <zlib.h>

#include "monster_generated.h"

int main() {
    flatbuffers::FlatBufferBuilder builder;
    auto name = builder.CreateString("Orc");
    builder.Finish(sdkapp::CreateMonster(builder, name, 80));

    const uLong size = builder.GetSize();
    std::vector<Bytef> compressed(compressBound(size));
    uLongf compressed_size = compressed.size();
    if (compress(compressed.data(), &compressed_size, builder.GetBufferPointer(), size) != Z_OK) {
        return EXIT_FAILURE;
    }

    std::vector<Bytef> restored(size);
    uLongf restored_size = restored.size();
    if (uncompress(restored.data(), &restored_size, compressed.data(), compressed_size) != Z_OK) {
        return EXIT_FAILURE;
    }

    const auto* monster = sdkapp::GetMonster(restored.data());
    if (monster->name()->str() != "Orc" || monster->hp() != 80) {
        return EXIT_FAILURE;
    }

    fmt::print("sdk-app OK: monster {} with hp {}, zlib {} ({} -> {} bytes)\n",
               monster->name()->str(), monster->hp(), zlibVersion(), size, compressed_size);
    return EXIT_SUCCESS;
}
