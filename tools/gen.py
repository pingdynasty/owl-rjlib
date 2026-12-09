#!/usr/bin/env python3
"""Generate the OWL adaptations in patches/ from the rjlib abstractions in rjlib/ and owl/.

An effect patch is a chain of rjlib effects between [adc~ 1 2] and [dac~ 1 2]: a mono effect runs once per channel,
a stereo one once. A synth patch plays an rjlib synth from MIDI: [notein] -> [poly] -> one synth per voice, summed
to both outputs, optionally followed by effects.

Each OWL parameter is an @owl receive, [r <Name> @owl <A..H> @min <min> @max <max> @default <default>], whose value
goes to the effect or synth control inlet as rjlib's "<method> <value>" message. A parameter with "curve": "exp" is
in MIDI note numbers and goes through [mtof] (a cutoff, for example). Fixed settings (a synth's preset) are sent once
at load. A synth's "presets" are stepped through with the push button. The patch folder gets a copy of every
abstraction the patch uses.

    python3 tools/gen.py            # writes patches/<Name>/<Name>.pd and the abstractions it needs
"""
import json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# owl/ first: its versions replace rjlib's (u_dispatch and u_loader without state saving, line~ for vline~)
RJ = [os.path.join(ROOT, "owl"), os.path.join(ROOT, "rjlib", "rj"), os.path.join(ROOT, "rjlib", "pd")]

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
    """every abstraction a patch uses, recursively"""
    for m in re.finditer(r"#X obj [-\d.]+ [-\d.]+ ([^\s;]+)", open(path, errors="replace").read()):
        p = find(m.group(1))
        if p and p not in seen:
            seen.add(p)
            deps(p, seen)
    return seen


def presets(synth, names):
    """the named presets of an rjlib synth's help patch: [(name, "method value, method value, ...")]"""
    text = open(os.path.join(ROOT, "rjlib", "rj", synth + "-help.pd"), errors="replace").read()
    found = {}
    for m in re.finditer(r"#X msg [-\d.]+ [-\d.]+ name (\S+) \\, (.*?);\n", text, re.S):
        found.setdefault(m.group(1), " ".join(m.group(2).split()).replace(" \\,", ","))
    return [(n, found[n]) for n in names]


def esc(text):
    return text.replace(",", " \\,").replace(";", " \\;")


class Patch:
    def __init__(self):
        self.objs, self.conns = [], []

    def obj(self, text, x, y, kind="obj"):
        self.objs.append("#X %s %d %d %s;" % (kind, x, y, text))
        return len(self.objs) - 1

    def connect(self, a, outlet, b, inlet):
        self.conns.append("#X connect %d %d %d %d;" % (a, outlet, b, inlet))

    def params(self, params, targets, x, y):
        """@owl receives -> scaling -> "<method> $1" into each (object, inlet) target; returns the next x"""
        for p in params:
            owl, name, method, lo, hi, default = p[:6]
            opts = p[6] if len(p) > 6 else {}
            r = self.obj("r %s @owl %s @min %g @max %g @default %g" % (name, owl, lo, hi, default), x, y)
            src = r
            if opts.get("curve") == "exp":
                src = self.obj("mtof", x, y + 25)
                self.connect(r, 0, src, 0)
            m = self.obj("%s \\$1" % method, x, y + 50, "msg")
            self.connect(src, 0, m, 0)
            for f, inlet in targets:
                self.connect(m, 0, f, inlet)
            x += 200
        return x

    def init(self, text, targets, x, y):
        lb = self.obj("loadbang", x, y)
        msg = self.obj(esc(text), x, y + 25, "msg")
        self.connect(lb, 0, msg, 0)
        for f, inlet in targets:
            self.connect(msg, 0, f, inlet)

    def effects(self, stages, src, y):
        """an effect chain from src (the left and right (object, outlet)); returns the chain's outputs and the next y"""
        for stage in stages:
            ins, outs = lets(find(stage["fx"]))
            sig_in = [i for i, k in enumerate(ins) if k == "inlet~"]
            sig_out = [i for i, k in enumerate(outs) if k == "outlet~"]
            ctl = [i for i, k in enumerate(ins) if k == "inlet"][0]
            if len(sig_in) >= 2:  # stereo effect
                fx = [self.obj(stage["fx"], 20, y + 140)]
                for c in (0, 1):
                    self.connect(src[c][0], src[c][1], fx[0], sig_in[c])
                src = [(fx[0], sig_out[0]), (fx[0], sig_out[1] if len(sig_out) > 1 else sig_out[0])]
            else:
                fx = [self.obj(stage["fx"], 20, y + 140), self.obj(stage["fx"], 320, y + 140)]
                for c in (0, 1):
                    if sig_in:
                        self.connect(src[c][0], src[c][1], fx[c], sig_in[0])
                src = [(fx[0], sig_out[0]), (fx[1], sig_out[0])]
            x = 640
            targets = [(f, ctl) for f in fx]
            if stage.get("init"):
                self.init(stage["init"], targets, x, y)
                x += 300
            self.params(stage.get("params", []), targets, x, y)
            y += 200
        return src, y

    def synth(self, spec, y):
        """MIDI notes -> [poly] -> one synth per voice; returns the summed output and the next y"""
        s = spec["synth"]
        n = spec.get("voices", 1)
        ins, outs = lets(find(s["fx"]))
        ctl = [i for i, k in enumerate(ins) if k == "inlet"][s.get("ctl", 1)]
        note = [i for i, k in enumerate(ins) if k == "inlet"][s.get("note", 0)]
        out = [i for i, k in enumerate(outs) if k == "outlet~"][0]
        ni = self.obj("notein", 20, y)
        poly = self.obj("poly %d 1" % n, 20, y + 30)
        pack = self.obj("pack f f f", 20, y + 60)
        self.connect(ni, 0, poly, 0)
        self.connect(ni, 1, poly, 1)
        for o in (2, 1, 0):
            self.connect(poly, o, pack, o)
        route = self.obj("route %s" % " ".join(str(v + 1) for v in range(n)), 20, y + 90)
        self.connect(pack, 0, route, 0)
        arg = s.get("arg", "")
        voices = [self.obj(("%s %s" % (s["fx"], arg)).strip(), 20 + 160 * v, y + 140) for v in range(n)]
        for v, f in enumerate(voices):
            self.connect(route, v, f, note)
        mix = self.obj("*~ %g" % s.get("gain", 1.0), 20, y + 180)
        for f in voices:
            self.connect(f, out, mix, 0)
        targets = [(f, ctl) for f in voices]
        x = 40 + 160 * n
        presets = globals()["presets"](s["fx"], s.get("presets", []))
        if presets:
            self.init(presets[0][1], targets, x, y - 60)
            # the push button steps through the presets
            r = self.obj("r Preset @owl Push @min 0 @max 1 @default 0", x, y)
            sel = self.obj("sel 1", x, y + 25)
            cnt = self.obj("f", x, y + 50)
            inc = self.obj("+ 1", x + 40, y + 50)
            mod = self.obj("mod %d" % len(presets), x + 80, y + 50)
            pick = self.obj("sel %s" % " ".join(str(i) for i in range(len(presets))), x, y + 80)
            self.connect(r, 0, sel, 0)
            self.connect(sel, 0, cnt, 0)
            self.connect(cnt, 0, inc, 0)
            self.connect(inc, 0, mod, 0)
            self.connect(mod, 0, cnt, 1)
            self.connect(mod, 0, pick, 0)
            for i, (pname, text) in enumerate(presets):
                m = self.obj(esc(text), x + 30 * i, y + 110 + 25 * i, "msg")
                self.connect(pick, i, m, 0)
                for f, inlet in targets:
                    self.connect(m, 0, f, inlet)
            x += 400
        elif s.get("init"):
            self.init(s["init"], targets, x, y - 60)
            x += 300
        first = dict(kv.split(" ", 1) for kv in presets[0][1].split(", ")) if presets else {}
        params = [p[:5] + [float(first.get(p[2], 0.5)) if p[5] is None else p[5]] + p[6:] for p in s.get("params", [])]
        self.params(params, targets, x, y)
        return [(mix, 0), (mix, 0)], y + 240

    def text(self):
        return [o for o in self.objs] + self.conns


def generate(name, spec):
    p = Patch()
    y = 20
    if "synth" in spec:
        src, y = p.synth(spec, y + 60)
    else:
        adc = p.obj("adc~ 1 2", 20, y)
        src = [(adc, 0), (adc, 1)]
    src, y = p.effects(spec.get("stages", []), src, y)
    dac = p.obj("dac~ 1 2", 20, y + 40)
    for c in (0, 1):
        p.connect(src[c][0], src[c][1], dac, c)
    p.obj(esc(spec["description"]), 20, y + 80, "text")

    d = os.path.join(ROOT, "patches", name)
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    main = os.path.join(d, name + ".pd")
    # objects first, then the connections: Pd numbers objects in file order
    head = "#N canvas 0 0 1400 %d 12;" % (y + 140)
    open(main, "w").write("\n".join([head] + p.objs + p.conns) + "\n")
    for dep in sorted(deps(main, set())):
        shutil.copy2(dep, d)
    return main


if __name__ == "__main__":
    import sys
    for name, spec in PATCHES.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]:
            continue
        generate(name, spec)
        print(name)
