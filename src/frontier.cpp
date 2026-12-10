#include "frontier.hpp"
#include "checkpoint.hpp"

namespace ae {
Json logical(const Frame& s) {
    return {{"frame_limit", s.frame_limit},
            {"lifetime_left", s.lifetime_left},
            {"frame_left", s.frame_left},
            {"work", s.work},
            {"minimum", s.minimum},
            {"status", label(s.status)},
            {"ports", s.ports},
            {"staged", s.staged ? Json(*s.staged) : Json(nullptr)},
            {"delivered", s.delivered ? Json(*s.delivered) : Json(nullptr)}};
}

Json logical(const VmState& s) {
    Json stack = Json::array();
    for (const auto& f : s.stack) {
        stack.push_back({{"id", f.id}, {"next", f.next}, {"bindings", f.bindings}});
    }
    return {{"frame", logical(s.frame)},     {"regs", s.regs},           {"memory", s.memory},
            {"touched", s.touched},          {"root_next", s.root_next}, {"stack", stack},
            {"invoke_price", s.invoke_price}};
}

Json logical(const Frame& f, const Bytes& signals) {
    return {{"frame", logical(f)}, {"signals", signals}};
}

namespace {
Frame decode_frame(const Json& j, const Lab& l) {
    Frame f(l.limits);
    require(j.at("frame_limit") == f.frame_limit, "checkpoint frame limit");
    f.work = natural(j.at("work"), l.limits.lifetime);
    f.lifetime_left = natural(j.at("lifetime_left"), l.limits.lifetime);
    f.frame_left = natural(j.at("frame_left"), l.limits.frame);
    require(f.work == l.limits.lifetime - f.lifetime_left && f.work == l.limits.frame - f.frame_left,
            "checkpoint first-frame charges");
    f.minimum = natural(j.at("minimum"));
    for (auto status :
         {Status::Yield, Status::Complete, Status::Fault, Status::FrameLimit, Status::LifetimeLimit})
        if (j.at("status") == label(status))
            f.status = status;
    require(f.status != Status::Pending, "invalid first-frame status");
    require(f.minimum == (f.status == Status::Yield ? (l.vm ? 1 : 5) : 0), "invalid pending operation");
    require(j.at("ports").size() == 4, "invalid ports length");
    for (int i = 0; i < 4; ++i)
        f.ports[i] = natural(j.at("ports").at(i), UINT32_MAX);
    if (!j.at("staged").is_null())
        f.staged = natural(j.at("staged"), UINT32_MAX);
    if (!j.at("delivered").is_null())
        f.delivered = natural(j.at("delivered"), UINT32_MAX);
    require(!f.delivered || f.status == Status::Complete, "invalid delivered response");
    return f;
}
} // namespace

VmState decode_vm(const Json& j, const Genome& m, const Lab& l) {
    VmState v(l.limits);
    v.frame = decode_frame(j.at("frame"), l);
    require(j.at("regs").size() == 8 && j.at("memory").size() == l.words &&
                j.at("touched").size() == l.words && j.at("stack").size() <= 3,
            "invalid VM frontier dimensions");
    for (unsigned i = 0; i < 8; ++i)
        v.regs[i] = natural(j.at("regs").at(i), UINT32_MAX);
    for (unsigned i = 0; i < l.words; ++i) {
        v.memory.push_back(natural(j.at("memory").at(i), UINT32_MAX));
        v.touched.push_back(j.at("touched").at(i).get<bool>());
    }
    v.root_next = natural(j.at("root_next"), m.main.size());
    v.invoke_price = natural(j.at("invoke_price"));
    const Body* body = &m.main;
    size_t cursor = v.root_next;
    for (auto& call : j.at("stack")) {
        Byte id = natural(call.at("id"), 7);
        require(cursor && body->at(cursor - 1).op == Op::Call && body->at(cursor - 1).callee() == id &&
                    call.at("bindings").size() == 4,
                "invalid return position");
        auto& row = body->at(cursor - 1);
        std::array<Byte, 4> regs{row.x, row.y, row.z, row.fourth()};
        for (size_t i = 0; i < 4; ++i) {
            if (!v.stack.empty())
                regs[i] = v.stack.back().bindings.at(regs[i]);
            require(call.at("bindings").at(i) == regs[i], "invalid call binding");
        }
        body = &m.definitions.at(id).rows;
        cursor = natural(call.at("next"), body->size());
        v.stack.push_back({id, cursor, regs});
    }
    require(v.frame.status == Status::Complete ? v.stack.empty() && cursor == body->size()
                                               : cursor < body->size(),
            "invalid primitive position");
    return v;
}

std::pair<Frame, Bytes> decode_ring(const Json& j, const Lab& l) {
    Bytes signals;
    require(j.at("signals").size() == 5, "invalid ring frontier length");
    for (auto& bit : j.at("signals"))
        signals.push_back(natural(bit, 1));
    return {decode_frame(j.at("frame"), l), std::move(signals)};
}

Json lane_record(Word rep, Word slot, Word e, const Material& m, Json state) {
    bool pending = state.at("frame").at("status") == "COMPLETE";
    return {{"id", {rep, 0, slot, e}},
            {"sha256", material_hash(m)},
            {"next_frame", pending ? 1 : 0},
            {"state", std::move(state)}};
}
Json episode_trace(Word slot, Word e, const Json& state, Count carry) {
    const auto& f = state.at("frame");
    return {{"slot", slot},
            {"episode", e},
            {"case", {e >> 2, (e >> 1) & 1, e & 1}},
            {"work", f.at("work")},
            {"status", f.at("status")},
            {"output", f.at("delivered")},
            {"invocation_price", state.value("invoke_price", Count(0))},
            {"carry_price", carry},
            {"state_sha256", digest(state.dump())}};
}
void check_lane(const Json& lane, Word rep, Word slot, Word e, const Material& m) {
    const auto& f = lane.at("state").at("frame");
    auto status = f.at("status");
    auto ports = status == "COMPLETE" ? Ports{} : RecallCase{e >> 2, (e >> 1) & 1, e & 1}.ports(0);
    require(lane.at("id") == Json({rep, 0, slot, e}) &&
                lane.at("sha256").get<std::string>() == material_hash(m) &&
                lane.at("next_frame") == (status == "COMPLETE" ? 1 : 0) && f.at("ports") == Json(ports),
            "checkpoint lane identity or world cursor mismatch");
}
} // namespace ae
