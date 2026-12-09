#!/usr/bin/env python3
"""Generate the OWL adaptations in patches/ from the rjlib abstractions in rjlib/.

Each patch is a chain of rjlib effects between [adc~ 1 2] and [dac~ 1 2]. A mono effect runs once per channel, a
stereo one once. Each OWL parameter is a [r Channel-X] (0..1), scaled to the effect parameter's range and sent to
the effect's control inlet as a "<name> <value>" message, as rjlib's u_dispatch expects. Fixed settings are sent
once at load. The patch folder gets a copy of every rjlib abstraction the patch uses.

    python3 tools/gen.py            # writes patches/<Name>/<Name>.pd and the abstractions it needs
"""
import json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# owl/ first: its u_dispatch and u_loader replace rjlib's state-saving versions
RJ = [os.path.join(ROOT, "owl"), os.path.join(ROOT, "rjlib", "rj"), os.path.join(ROOT, "rjlib", "pd")]

# name: description, [stages]; a stage is {"fx": abstraction, "params": [(owl, param, min, max)], "init": "msg"}
PATCHES = json.load(open(os.path.join(ROOT, "tools", "patches.json")))


def find(cls):
    for d in RJ:
        p = os.path.join(d, cls + ".pd")
        if os.path.exists(p):
            return p
    return None


def lets(path):
    """the top-level inlets and outlets of an abstraction, in Pd's order (by x): lists of 'inlet' / 'inlet~'"""
    depth, ins, outs = 0, [], []
    for chunk in open(path, errors="replace").read().split(";\n"):
        t = chunk.split()
        if not t:
            continue
        if t[:2] == ["#N", "canvas"]:
            depth += 1
        elif t[:2] == ["#X", "restore"]:
            depth -= 1
        elif depth == 1 and t[:2] == ["#X", "obj"] and len(t) > 4:
            if t[4] in ("inlet", "inlet~"):
                ins.append((float(t[2]), t[4]))
            if t[4] in ("outlet", "outlet~"):
                outs.append((float(t[2]), t[4]))
    return [k for _, k in sorted(ins)], [k for _, k in sorted(outs)]


def deps(path, seen):
    """every rjlib abstraction a patch uses, recursively"""
    for m in re.finditer(r"#X obj [-\d.]+ [-\d.]+ ([^\s;]+)", open(path, errors="replace").read()):
        cls = m.group(1)
        p = find(cls)
        if p and p not in seen:
            seen.add(p)
            deps(p, seen)
    return seen


def generate(name, spec):
    objs, conns = [], []

    def obj(text, x, y, kind="obj"):
        objs.append("#X %s %d %d %s;" % (kind, x, y, text))
        return len(objs) - 1

    adc = obj("adc~ 1 2", 20, 20)
    src = [(adc, 0), (adc, 1)]  # the current left and right signal
    for s, stage in enumerate(spec["stages"]):
        ins, outs = lets(find(stage["fx"]))
        sig_in = [i for i, k in enumerate(ins) if k == "inlet~"]
        sig_out = [i for i, k in enumerate(outs) if k == "outlet~"]
        ctl = [i for i, k in enumerate(ins) if k == "inlet"][0]
        y = 200 + 160 * s
        if len(sig_in) >= 2:  # stereo effect
            fx = [obj(stage["fx"], 20, y)]
            conns += ["%d %d %d %d" % (src[c][0], src[c][1], fx[0], sig_in[c]) for c in (0, 1)]
            src = [(fx[0], sig_out[0]), (fx[0], sig_out[1] if len(sig_out) > 1 else sig_out[0])]
        else:
            fx = [obj(stage["fx"], 20, y), obj(stage["fx"], 320, y)]
            for c in (0, 1):
                if sig_in:
                    conns.append("%d %d %d %d" % (src[c][0], src[c][1], fx[c], sig_in[0]))
            src = [(fx[0], sig_out[0]), (fx[1], sig_out[0])]
        x = 640
        if stage.get("init"):
            lb = obj("loadbang", x, y - 60)
            msg = obj(stage["init"].replace(",", " \\,"), x, y - 30, "msg")
            conns.append("%d 0 %d 0" % (lb, msg))
            conns += ["%d 0 %d %d" % (msg, f, ctl) for f in fx]
            x += 260
        for owl, par, lo, hi in stage["params"]:
            r = obj("r Channel-%s" % owl, x, y - 120)
            m = obj("* %g" % (hi - lo), x, y - 95)
            a = obj("+ %g" % lo, x, y - 70)
            msg = obj("%s \\$1" % par, x, y - 45, "msg")
            conns += ["%d 0 %d 0" % (r, m), "%d 0 %d 0" % (m, a), "%d 0 %d 0" % (a, msg)]
            conns += ["%d 0 %d %d" % (msg, f, ctl) for f in fx]
            x += 140
    dac = obj("dac~ 1 2", 20, 220 + 160 * len(spec["stages"]))
    conns += ["%d %d %d %d" % (src[c][0], src[c][1], dac, c) for c in (0, 1)]

    d = os.path.join(ROOT, "patches", name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    main = os.path.join(d, name + ".pd")
    text = ["#N canvas 0 0 1200 %d 12;" % (300 + 160 * len(spec["stages"]))] + objs
    text.append("#X text 20 %d %s;" % (260 + 160 * len(spec["stages"]), spec["description"].replace(",", " \\,").replace(";", " \\;")))
    text += ["#X connect %s;" % c for c in conns]
    open(main, "w").write("\n".join(text) + "\n")
    for p in sorted(deps(main, set())):
        shutil.copy2(p, d)
    return main


if __name__ == "__main__":
    for name, spec in PATCHES.items():
        generate(name, spec)
        print(name)
