"""Trace a recorded edit through subsequent births without searching for a replacement."""

from copy import deepcopy

from checkpoint5_summary import check, sha
from history_store import decode
from opportunity import ROW
from replacement_plan import material

KINDS = ("copy", "replace", "insert", "delete", "factor", "inline", "drop", "elite")


def edit(row):
    kind = KINDS[row[14]]
    body = "main" if row[15] == 0xFFFFFFFF else str(row[15])
    return dict(kind=kind, body=body, pos=row[16], field=row[24] if row[13] & 8 else None)


def reconstruct(cpu, package):
    """The frozen scalar service checks each edit result, child fingerprint and copy flag."""
    choice = package["choice"]
    slots = bytes.fromhex(choice["slots"])
    raw = bytes.fromhex(package["records"])
    evidence = package["evidence"]
    check(
        sha(raw) == evidence["records_sha256"]
        and len(raw) == ROW.size * (len(slots) - 1) == ROW.size * evidence["edges"],
        "path length or digest",
    )
    programs = [package["founder"]]
    edits = [None]
    for birth, row in enumerate(ROW.iter_unpack(raw), 1):
        check(row[10] == slots[birth - 1], "parent slot")
        parent = programs[-1]
        result = cpu.request(
            "replay_path",
            founder=parent,
            records=raw[(birth - 1) * ROW.size : birth * ROW.size].hex(),
        )
        child = result["program"]
        check(
            result["samples"] == [sha(material(parent))]
            and (child == parent) == bool(row[13] & 32),
            "per-birth replay",
        )
        action = None
        if child != parent:
            check(row[19] == 0, "change without applied edit")
            action = edit(row)
            if action["field"] is not None:
                before = body(parent, action["body"])[action["pos"]]
                after = body(child, action["body"])[action["pos"]]
                f = operand(before, action["field"])
                check(
                    (before[f], after[f]) == row[25:27]
                    and before[:f] + before[f + 1 :] == after[:f] + after[f + 1 :],
                    "local field",
                )
        programs.append(child)
        edits.append(action)
    check(
        programs[-1] == package["program"] and sum(x is not None for x in edits) == choice["edits"],
        "path endpoint or edits",
    )
    return programs, edits


def body(p, key):
    return p["main"] if key == "main" else p["definitions"][key]


def operand(row, field):
    # Receipts put the callee last. Assembly puts it before the four registers.
    if row[0] == "CALL":
        return 1 if field == 4 else field + 2
    return field + 1


def splice(program, key, pos, removed, replacement):
    """lab::apply rebases surviving jumps at or beyond the end of the removed span."""
    out = deepcopy(program)
    rows = body(out, key)
    check(0 <= pos <= len(rows) - removed, "splice position")
    for row in rows:
        if row[0] == "JNZ" and row[2] >= pos + removed:
            row[2] += len(replacement) - removed
    rows[pos : pos + removed] = deepcopy(replacement)
    return out


def span(action, before, after):
    kind, key = action["kind"], action["body"]
    if kind == "drop":
        return 0, 0
    removed = {"insert": 0, "factor": 2}.get(kind, 1)
    return removed, removed + len(body(after, key)) - len(body(before, key))


def exact_gain(parent, child, action):
    """Recover the parent from just the inverse edit, then restore the child."""
    key, pos, kind = action["body"], action["pos"], action["kind"]
    removed, added = span(action, parent, child)
    if kind == "drop":
        undo = deepcopy(child)
        undo["definitions"][key] = deepcopy(body(parent, key))
        redo = deepcopy(undo)
        del redo["definitions"][key]
    else:
        original = body(parent, key)
        current = body(child, key)
        undo = splice(child, key, pos, added, original[pos : pos + removed])
        if kind == "delete":
            # Deletion redirects jumps to the successor. Recover original incoming targets.
            for i, r in enumerate(original):
                if r[0] == "JNZ" and r[2] == pos:
                    body(undo, key)[i][2] = pos
        if kind == "factor":
            (created,) = child["definitions"].keys() - parent["definitions"].keys()
            del undo["definitions"][created]
        redo = splice(undo, key, pos, removed, current[pos : pos + added])
        if kind == "factor":
            redo["definitions"][created] = deepcopy(body(child, created))
    check(
        material(undo) == material(parent) and material(redo) == material(child),
        "broken gain inverse",
    )
    return undo, redo


def valid_structure(p):
    defs = p["definitions"]
    if not 1 <= len(p["main"]) <= 64 or any(not 2 <= len(rows) <= 8 for rows in defs.values()):
        return False
    sizes = {}
    for _ in range(3):
        found = {}
        for name, rows in defs.items():
            if all(r[0] != "CALL" or str(r[1]) in sizes for r in rows):
                found[name] = sum(sizes[str(r[1])] if r[0] == "CALL" else 1 for r in rows)
        sizes = found
    return (
        sizes.keys() == defs.keys()
        and max(sizes.values(), default=0) <= 64
        and all(r[0] != "CALL" or str(r[1]) in defs for r in p["main"])
        and all(r[0] != "JNZ" or 0 <= r[2] <= len(p["main"]) for r in p["main"])
    )


class Excluded(Exception):
    """A recorded change has no unique local inverse in the later background."""


def track(programs, edits, birth):
    """Nonnegative identities refer to original rows. Fresh insertions get negative IDs."""
    action = edits[birth]
    key, pos, kind, field = (action[k] for k in ("body", "pos", "kind", "field"))
    if kind in ("factor", "inline", "drop"):
        raise Excluded("structural_" + kind, birth)
    old = body(programs[birth - 1], key)
    # Include the end sentinel in every coordinate transformation.
    ids = list(range(len(old) + 1))
    if kind == "delete":
        del ids[pos]
    elif kind == "insert":
        ids.insert(pos, -1)
    previous = old[pos] if kind != "insert" else None
    gained = body(programs[birth], key)[pos] if kind != "delete" else None
    f = operand(previous, field) if field is not None else None
    target = ids[gained[2]] if gained and gained[0] == "JNZ" and f in (None, 2) else None
    incoming = {
        i for i, row in enumerate(old) if kind == "delete" and row[0] == "JNZ" and row[2] == pos
    }
    calls = {str(r[1]) for r in (previous, gained) if r and r[0] == "CALL"}
    for j in range(birth + 1, len(programs)):
        e = edits[j]
        if e is None:
            continue
        b, k, q = e["body"], e["kind"], e["pos"]
        if k == "drop" and b in calls:
            raise Excluded("dropped_binding", j)
        if k == "inline" and str(body(programs[j - 1], b)[q][1]) == key:
            raise Excluded("inlined_body", j)
        if b != key:
            continue
        if k == "drop":
            raise Excluded("dropped_body", j)
        removed, added = span(e, programs[j - 1], programs[j])
        if kind == "delete":
            if k == "replace" and ids[q] in incoming and e["field"] != 0:
                raise Excluded("ambiguous_incoming_jump", j)
            # Preserve the two flanking identities, including either boundary.
            if (removed and q <= pos and q + removed >= pos) or (not removed and q == pos):
                if k != "replace":
                    raise Excluded("ambiguous_gap", j)
        elif q <= pos < q + removed:
            if k != "replace":
                raise Excluded(
                    {"delete": "deleted", "inline": "inlined", "factor": "factored"}[k], j
                )
            if field is None or e["field"] in (None, field):
                raise Excluded("overwritten", j)
        if k != "replace":
            ids[q : q + removed] = [-(j * 16 + x) for x in range(added)]
            if q <= pos:
                pos += added - removed
        check(len(ids) == len(body(programs[j], key)) + 1, "lost row identity")
        if target is not None and target not in ids:
            raise Excluded("deleted_jump_target", j)
        if previous and previous[0] == "JNZ" and f in (None, 2) and previous[2] not in ids:
            if not (kind == "delete" and previous[2] == action["pos"]):
                raise Excluded("deleted_jump_target", j)
    return pos, ids


def endpoint(programs, edits, birth):
    """Exactly one local undo. Never inspect a test result to choose a site."""
    e = edits[birth]
    key, at, kind, field = (e[k] for k in ("body", "pos", "kind", "field"))
    parent, child = programs[birth - 1 : birth + 1]
    exact_gain(parent, child, e)
    anchor = programs[-1]
    try:
        pos, ids = track(programs, edits, birth)
    except Excluded as reason:
        return dict(status=reason.args[0], at_birth=reason.args[1])
    rows = body(anchor, key)
    prior = deepcopy(body(parent, key)[at]) if kind != "insert" else None
    if kind == "insert":
        if any(r[0] == "JNZ" and r[2] == pos for r in rows):
            return dict(status="ambiguous_incoming_jump")
        remove, put = 1, []
    else:
        f = operand(prior, field) if field is not None else None
        if prior[0] == "JNZ" and f in (None, 2):
            targets = ids.copy()
            if kind == "delete":
                targets.insert(pos, at)
            if prior[2] not in targets:
                return dict(status="deleted_jump_target")
            prior[2] = targets.index(prior[2])
        if field is not None:
            r = rows[pos].copy()
            r[f] = prior[f]
            prior = r
        remove, put = int(kind != "delete"), [prior]
    undone = splice(anchor, key, pos, remove, put)
    if kind == "delete":
        for i, row in enumerate(body(parent, key)):
            if i != at and row[0] == "JNZ" and row[2] == at and i in ids:
                # A later replacement of this incoming jump breaks the original binding.
                p = ids.index(i)
                if rows[p][0] != "JNZ" or rows[p][2] != pos:
                    return dict(status="ambiguous_incoming_jump")
                body(undone, key)[p + int(p >= pos)][2] = pos
    if not valid_structure(undone):
        return dict(status="structurally_invalid", pos=pos)
    restored = splice(undone, key, pos, len(put), rows[pos : pos + remove])
    check(material(restored) == material(anchor), "broken endpoint inverse")
    return dict(
        status="mapped",
        pos=pos,
        removed=rows[pos : pos + remove],
        replacement=put,
        reverted=undone,
        restored_sha256=sha(material(restored)),
    )


def variants(program, mapping, key):
    raw = material(program)
    sham = decode(raw)
    check(material(sham) == raw, "sham mismatch")
    out = dict(original=program, sham=sham)
    if mapping["status"] == "mapped":
        undo = mapping["reverted"]
        restored = splice(
            undo, key, mapping["pos"], len(mapping["replacement"]), mapping["removed"]
        )
        check(
            material(restored) == raw and sha(raw) == mapping["restored_sha256"],
            "restoration mismatch",
        )
        out.update(reverted=undo, restored=restored)
    return out
