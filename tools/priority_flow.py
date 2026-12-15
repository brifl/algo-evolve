"""Offline diagnostic GET walk. No VM requests, new cases or feedback to selection."""

from checkpoint5_summary import check


def get_flow(program, case, trial, differing=0):
    """Follow explicit data operands from the post-PUT bank to the last delivered OUT.

    Only walk suffixes containing a possible LD. The recorded GET work bounds
    the walk, including the last paid fault and any unfinished frame. Each bit
    denotes an original word. Arithmetic can cancel a dependency, so this is
    evidence of a path, not of a causal or correct change of answer.
    """
    left = trial["op_work"][0]
    if not left or not trial["executed"][2]:
        return []
    mem = trial["after_put"][3].copy()
    sources = [1 << j for j in range(16)]
    overwritten = 0
    events = []
    for q, ports in enumerate(case["ports"][4:]):
        if not left:
            break
        regs = [0] * 8
        deps = [0] * 8
        rows, binding, pc = program["main"], range(8), 0
        stack = []
        output, flow = None, 0
        written = 0
        loads = []
        complete = False
        while True:
            if pc == len(rows):
                if not stack:
                    complete = True
                    break
                rows, binding, pc = stack.pop()
                continue
            if not left:
                break
            op, *args = rows[pc]
            pc += 1
            if op == "CALL":
                stack.append((rows, binding, pc))
                binding = [binding[i] for i in args[1:]]
                rows, pc = program["definitions"][str(args[0])], 0
                continue
            left -= 1
            if op == "END":
                complete = True
                break
            x = binding[args[0]]
            if op in ("IMM", "IN"):
                regs[x] = args[1] if op == "IMM" else ports[args[1]]
                deps[x] = 0
            elif op == "OUT":
                output, flow = regs[x], deps[x]
            elif op == "JNZ":
                if regs[x]:
                    pc = args[1]
            elif op in ("LD", "ST"):
                y = binding[args[1]]
                addr = regs[y if op == "LD" else x]
                if addr >= len(mem):
                    break
                flag = 1 << addr
                if op == "ST":
                    mem[addr], sources[addr] = regs[y], deps[y]
                    written |= flag
                    overwritten |= flag
                else:
                    regs[x], deps[x] = mem[addr], sources[addr]
                    loads.append([addr, regs[x], not (written & flag), not (overwritten & flag)])
            else:
                check(op in ("ADD", "MUL", "SLT"), "unknown diagnostic operation")
                y, z = binding[args[1]], binding[args[2]]
                a, b = regs[y], regs[z]
                if op == "SLT":
                    regs[x] = int((a ^ 2**31) < (b ^ 2**31))
                else:
                    regs[x] = (a + b if op == "ADD" else a * b) % 2**32
                deps[x] = deps[y] | deps[z]
        check(complete == (q + 4 < trial["frames"]), "diagnostic GET completion")
        check((output if complete else None) == trial["outputs"][q], "diagnostic GET answer")
        if loads or flow:
            events.append(
                dict(
                    query=q,
                    loads=loads,
                    delivered=output if complete else None,
                    sources=flow if complete else 0,
                    sensitive_sources=flow & differing if complete else 0,
                )
            )
    check(not left, "diagnostic GET work")
    return events


def observe_reads(program, cases, trials, birth, counts, examples):
    for i, (case, trial) in enumerate(zip(cases, trials, strict=True)):
        other = trials[i ^ 2]
        diff = 0
        if len(trial["after_put"]) == len(other["after_put"]) == 4:
            diff = sum(
                1 << j
                for j, (x, y) in enumerate(
                    zip(trial["after_put"][3], other["after_put"][3], strict=True)
                )
                if x != y
            )
        for event in get_flow(program, case, trial, diff):
            counts["get_loads"] += len(event["loads"])
            for addr, _, early, original in event["loads"]:
                counts["before_frame_store"] += early
                counts["before_overwrite"] += original
                counts["load_differing"] += int(original and bool(diff & (1 << addr)))
            counts["answers_from_memory"] += int(bool(event["sources"]))
            counts["answers_from_differing"] += int(bool(event["sensitive_sources"]))
            kind = (
                "sensitive"
                if event["sensitive_sources"]
                else "output"
                if event["sources"]
                else "early"
                if any(x[3] for x in event["loads"])
                else "late"
            )
            if kind not in examples:
                examples[kind] = dict(id=birth, case=12 + i, **event)
