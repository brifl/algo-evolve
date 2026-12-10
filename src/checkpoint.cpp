#include "checkpoint.hpp"
#include <algorithm>
#include <cerrno>
#include <fcntl.h>
#include <fstream>
#include <functional>
#include <streambuf>
#include <set>
#include <random>
#include <sys/file.h>
#include <unistd.h>

namespace ae {
namespace {
constexpr size_t chunk_size = 64 * 1024;
constexpr std::string_view schema = "algo-evolve.snapshot/1";

void syscheck(bool ok, const fs::path& path) {
    if (!ok)
        throw std::system_error(errno, std::generic_category(), path.string());
}
void sync_path(const fs::path& path) {
    int fd = open(path.c_str(), O_RDONLY | O_CLOEXEC);
    syscheck(fd >= 0, path);
    int error = fsync(fd) == 0 ? 0 : errno;
    close(fd);
    if (error)
        throw std::system_error(error, std::generic_category(), path.string());
}
void atomic_bytes(const fs::path& path, std::span<const Byte> data) {
    auto tmp = path;
    tmp += ".tmp";
    try {
        std::ofstream f;
        f.exceptions(std::ios::badbit | std::ios::failbit);
        f.open(tmp, std::ios::binary | std::ios::trunc);
        f.write(reinterpret_cast<const char*>(data.data()), data.size());
        f.close();
        sync_path(tmp);
        fs::rename(tmp, path);
        sync_path(path.parent_path());
    } catch (...) {
        std::error_code ignored;
        fs::remove(tmp, ignored);
        throw;
    }
}
std::span<const Byte> bytes(std::string_view s) {
    return {reinterpret_cast<const Byte*>(s.data()), s.size()};
}
std::string read_text(const fs::path& path, Count limit) {
    auto n = fs::file_size(path);
    require(n <= limit, "section exceeds host limit: " + path.string());
    std::string s(n, '\0');
    std::ifstream f(path, std::ios::binary);
    require(bool(f.read(s.data(), n)), "short section: " + path.string());
    return s;
}
Count disk_bytes(const fs::path& dir) {
    Count used = 0;
    for (const auto& p : fs::recursive_directory_iterator(dir))
        if (p.is_regular_file())
            used = sum(used, p.file_size());
    return used;
}
// Use the same encoder for sizing/checksumming and writing. The encoded state never
// needs a second world-sized allocation. BJData integers have little-endian payloads.
class ChunkWriter : public std::streambuf {
  public:
    using Sink = std::function<void(std::span<const Byte>)>;
    explicit ChunkWriter(Sink sink) : sink(std::move(sink)) { reset(); }
    int sync() override {
        if (pptr() != pbase())
            sink({reinterpret_cast<const Byte*>(pbase()), size_t(pptr() - pbase())});
        reset();
        return 0;
    }

  protected:
    int_type overflow(int_type ch) override {
        sync();
        if (!traits_type::eq_int_type(ch, traits_type::eof()))
            sputc(traits_type::to_char_type(ch));
        return traits_type::not_eof(ch);
    }

  private:
    void reset() { setp(buffer.data(), buffer.data() + buffer.size()); }
    Sink sink;
    std::array<char, chunk_size> buffer;
};
class ChunkReader : public std::streambuf {
  public:
    ChunkReader(fs::path base, const Json& section, Count limit)
        : base(std::move(base)), chunks(section.at("chunks")),
          left(natural(section.at("bytes"), limit)) {
        require(chunks.is_array() && chunks.size() == left / chunk_size + (left % chunk_size != 0),
                "invalid checkpoint chunk count: " + this->base.string());
    }

  protected:
    int_type underflow() override {
        if (!left)
            return traits_type::eof();
        auto& chunk = chunks.at(index);
        auto path = base.string() + "-" + std::to_string(index++);
        auto n = std::min<Count>(left, chunk_size);
        require(chunk.at("bytes") == n && fs::file_size(path) == n,
                "checkpoint section length: " + path);
        buffer = read_text(path, n);
        require(sha256(bytes(buffer)) == chunk.at("sha256").get<std::string>(),
                "checkpoint checksum: " + path);
        left -= n;
        setg(buffer.data(), buffer.data(), buffer.data() + buffer.size());
        return traits_type::to_int_type(*gptr());
    }

  private:
    fs::path base;
    const Json& chunks;
    Count left;
    size_t index{};
    std::string buffer;
};
bool valid_id(const std::string& s) {
    return s.size() == 64 && s.find_first_not_of("0123456789abcdef") == s.npos;
}
} // namespace

std::string new_run_id() {
    std::random_device entropy;
    return digest(std::to_string(entropy()) + "-" +
                  std::to_string(Clock::now().time_since_epoch().count()));
}

Count elapsed_us(Clock::time_point start) {
    return std::chrono::duration_cast<std::chrono::microseconds>(Clock::now() - start).count();
}
std::string digest(std::string_view data) { return sha256(bytes(data)); }

void save_json(const fs::path& path, const Json& value) {
    auto s = value.dump() + "\n";
    atomic_bytes(path, bytes(s));
}

RunStore::RunStore(fs::path directory, bool writer) : dir(fs::absolute(directory)), lease(-1) {
    if (!writer)
        return;
    sync_path(dir.parent_path());
    lease = open(dir.c_str(), O_DIRECTORY | O_RDONLY | O_CLOEXEC);
    syscheck(lease >= 0, dir);
    if (flock(lease, LOCK_EX | LOCK_NB) < 0) {
        close(lease);
        throw std::runtime_error("run already has a writer: " + dir.string());
    }
    try {
        used = disk_bytes(dir);
    } catch (...) {
        close(lease);
        throw;
    }
}
RunStore::~RunStore() {
    if (lease >= 0)
        close(lease);
}

void RunStore::reserve(Count size, const fs::path& section) const {
    auto available = fs::space(dir).available;
    require(size <= quota - std::min(used, quota) && size <= available,
            section.string() + " insufficient storage: required_bytes=" + std::to_string(size) +
                " used_bytes=" + std::to_string(used) + " quota_bytes=" + std::to_string(quota) +
                " available_bytes=" + std::to_string(available));
}

void RunStore::record(const fs::path& relative, const Json& value) {
    auto started = Clock::now();
    auto path = dir / relative;
    auto s = value.dump() + "\n";
    if (fs::exists(path)) {
        require(read_text(path, host_limit) == s, "conflicting committed record: " + path.string());
        record_us += elapsed_us(started);
        return;
    }
    reserve(s.size(), relative);
    if (fs::create_directories(path.parent_path()))
        sync_path(dir);
    auto tmp = fs::path(path.string() + ".tmp");
    auto stale = fs::exists(tmp) ? fs::file_size(tmp) : 0;
    atomic_bytes(path, bytes(s));
    used = sum(used - stale, s.size());
    record_us += elapsed_us(started);
}

Json RunStore::publish(const Json& resolved, const Json& frontier, unsigned keep) {
    auto started = Clock::now();
    auto root = dir / "checkpoints";
    if (fs::create_directory(root))
        sync_path(dir);
    // Only this writer can own this unpublished directory. A killed writer may leave it behind.
    auto tmp = root / ".staging";
    if (fs::exists(tmp)) {
        used -= disk_bytes(tmp);
        fs::remove_all(tmp);
    }
    auto latest = root / "latest";
    Count old_pointer = fs::exists(latest) ? fs::file_size(latest) : 0;
    Json header = {{"schema", schema},
                   {"sections", Json::object()},
                   {"previous", published},
                   {"sequence", fs::exists(root / "latest")
                                    ? sum(natural(read_json(root / "latest").at("sequence")), 1)
                                    : 1}};
    auto manifest = resolved.dump() + "\n";
    Count total = 0;
    auto encode = [&](const std::string& name, const ChunkWriter::Sink& sink) {
        ChunkWriter chunks(sink);
        std::ostream out(&chunks);
        out.exceptions(std::ios::badbit | std::ios::failbit);
        if (name == "resolved")
            out.write(manifest.data(), manifest.size());
        else
            Json::to_bjdata(frontier, out);
        out.flush();
    };
    for (const auto name : {"resolved", "frontier"}) {
        Count length = 0;
        Json chunks = Json::array();
        encode(name, [&](auto part) {
            chunks.push_back({{"bytes", part.size()}, {"sha256", sha256(part)}});
            length = sum(length, part.size());
            peak_chunk = std::max<Count>(peak_chunk, part.size());
        });
        require(length <= host_limit, "checkpoint section exceeds host budget");
        header["sections"][name] = {{"bytes", length}, {"chunks", std::move(chunks)}};
        total = sum(total, length);
    }
    auto id = digest(header.dump() + "\n");
    Json pointer = {{"id", id}, {"sequence", header.at("sequence")}};
    total = sum(total, header.dump().size() + pointer.dump().size() + 2);
    reserve(total, "checkpoint");
    fs::create_directory(tmp);
    try {
        for (const std::string name : {"resolved", "frontier"}) {
            size_t index = 0;
            encode(name, [&](auto part) {
                atomic_bytes(tmp / (name + "-" + std::to_string(index++)), part);
            });
        }
        save_json(tmp / "manifest.json", header);
        auto target = root / id;
        if (fs::exists(target)) {
            // An earlier crash may have published this exact directory before latest.
            Json check;
            RunStore verifier(dir, false);
            verifier.host_limit = host_limit;
            verifier.restore(target, check);
            old_pointer += disk_bytes(target);
            fs::remove_all(tmp);
        } else
            fs::rename(tmp, target);
        sync_path(root);
        save_json(root / "latest", pointer);
        used = sum(used - old_pointer, total);
    } catch (...) {
        std::error_code ignored;
        fs::remove_all(tmp, ignored);
        throw;
    }
    // Follow the checkpoint we actually resumed. A corrupt newer sibling or an
    // orphan from an interrupted rename must never displace that usable parent.
    published = id;
    std::set<std::string> retain{id};
    auto ancestor = header.at("previous").get<std::string>();
    while (!ancestor.empty() && retain.size() < std::max(1u, keep)) {
        require(valid_id(ancestor), "invalid previous checkpoint identity");
        if (!fs::is_directory(root / ancestor))
            break;
        require(retain.insert(ancestor).second, "checkpoint history cycle");
        ancestor = read_json(root / ancestor / "manifest.json").at("previous").get<std::string>();
    }
    for (const auto& entry : fs::directory_iterator(root)) {
        auto name = entry.path().filename().string();
        if (entry.is_directory() && valid_id(name) && !retain.contains(name)) {
            used -= disk_bytes(entry.path());
            fs::remove_all(entry.path());
        }
    }
    sync_path(root);
    last_write_us = elapsed_us(started);
    write_us += last_write_us;
    last_bytes = total;
    return pointer;
}

Json RunStore::restore(const fs::path& path, Json& resolved) {
    auto started = Clock::now();
    auto id = path.filename().string();
    if (id == "latest")
        id = read_json(path).at("id");
    require(valid_id(id), "invalid checkpoint identity");
    auto base = dir / "checkpoints" / id;
    auto header = read_json(base / "manifest.json");
    require(header.at("schema") == schema, "incompatible checkpoint version: " + id);
    require(digest(read_text(base / "manifest.json", host_limit)) == id,
            "checkpoint manifest checksum: " + id);
    require(header.at("sections").size() == 2, "unknown checkpoint section");
    const auto& sections = header.at("sections");
    ChunkReader input(base / "resolved", sections.at("resolved"), host_limit);
    auto exact = read_text(dir / "resolved.json", host_limit);
    for (char c : exact)
        require(input.sbumpc() == std::char_traits<char>::to_int_type(c),
                "resolved manifest checksum differs from checkpoint");
    require(input.sgetc() == std::char_traits<char>::eof(),
            "resolved manifest length differs from checkpoint");
    resolved = read_json(dir / "resolved.json");
    ChunkReader state(base / "frontier", sections.at("frontier"), host_limit);
    std::istream stream(&state);
    auto frontier = Json::from_bjdata(stream);
    source = id;
    published = id;
    read_us += elapsed_us(started);
    return frontier;
}
} // namespace ae
