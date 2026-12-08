#!/usr/bin/env python3
"""Personality: a persona the user picks for Claude or any other AI, whose growth comes from the AI Observer record.

Commands
  list                      personas in personas/
  pick <id>                 make a persona the active one (~/.claude-personality/active)
  voice                     the few lines Claude needs this session: name, title, voice, traits grown so far,
                            the line for the last Observer event
  card --out card.svg       a hand-inked card: portrait, title, tier seal, stats from the record
  prompt --target T         the persona as a system prompt for any model:
                              plain      paste into ChatGPT, a Custom GPT, a Gemini Gem, LM Studio, Open WebUI
                              json       a system message for any chat API
                              agents     a section for AGENTS.md, GEMINI.md or Cursor rules
                              modelfile  an Ollama Modelfile (--base llama3.1)
  new <id>                  start a persona from personas/TEMPLATE.json

Options for voice and card
  --persona <id>            else $CLAUDE_PERSONA, else ~/.claude-personality/active, else personas/ACTIVE
  --state <path>            AI Observer state.json; else $OBSERVER_HOME/state.json, else ~/.observer/state.json
  --state-json '<json>'     the same state inline (claude.ai, where the record lives in memory)
  --demo-tier N             draw a card at tier N with example numbers (for previews only)

Standard library only. Python 3.8 or newer.
"""
import argparse
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PERSONAS = os.path.join(ROOT, "personas")
sys.path.insert(0, HERE)
from ink import (INK, RED, PAPER, Rand, blob, fmt, frame, jitter_line, paper, path_d, stroke, svg,  # noqa: E402
                 text)

ROMAN = ["0", "I", "II", "III", "IV", "V"]


# ------------------------------------------------------------------ loading

def active_id(arg):
    if arg:
        return arg
    if os.environ.get("CLAUDE_PERSONA"):
        return os.environ["CLAUDE_PERSONA"]
    p = os.path.expanduser("~/.claude-personality/active")
    for f in (p, os.path.join(PERSONAS, "ACTIVE")):
        if os.path.exists(f):
            v = open(f, encoding="utf-8").read().strip()
            if v:
                return v
    return "owl"


def load_persona(pid):
    path = os.path.join(PERSONAS, pid + ".json")
    if not os.path.exists(path):
        sys.exit("no persona %s; have: %s" % (pid, ", ".join(list_ids())))
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def list_ids():
    return sorted(f[:-5] for f in os.listdir(PERSONAS)
                  if f.endswith(".json") and f not in ("growth.json", "TEMPLATE.json"))


def load_growth():
    with open(os.path.join(PERSONAS, "growth.json"), encoding="utf-8") as fh:
        return json.load(fh)


def load_state(a):
    if getattr(a, "demo_tier", None) is not None:
        t = max(0, min(5, a.demo_tier))
        lv = [1, 2, 4, 7, 11, 16][t]
        return {"tier": t, "level": lv, "xp": 20 * (lv - 1) ** 2 + 5, "next_level_xp": 20 * lv ** 2,
                "stats": {"memory": 4 + 6 * t, "insight": t, "adaptability": 2 * t, "saves": [0, 1, 5, 12, 22, 45][t],
                          "relapses": [0, 1, 2, 2, 3, 3][t], "discipline": [None, .5, .71, .86, .88, .94][t],
                          "streak": 2 * t, "best_streak": 3 * t},
                "last_event": {"type": "save", "id": "L3"} if t else None, "demo": True}
    if getattr(a, "state_json", None):
        return json.loads(a.state_json)
    for p in [a.state, os.path.join(os.environ.get("OBSERVER_HOME", ""), "state.json") if os.environ.get("OBSERVER_HOME")
              else None, "~/.observer/state.json"]:
        if p and os.path.exists(os.path.expanduser(p)):
            with open(os.path.expanduser(p), encoding="utf-8") as fh:
                return json.load(fh)
    return {"tier": 0, "level": 0, "xp": 0, "stats": {}, "last_event": None}


def title_of(p, tier):
    return p["titles"].get(str(tier), p["titles"].get("1", ""))


def event_line(p, st):
    ev = st.get("last_event") or {}
    line = p.get("events", {}).get(ev.get("type", ""), "")
    return line.replace("{level}", str(st.get("level", ""))).replace("{title}", title_of(p, st.get("tier", 0)))


# ------------------------------------------------------------------ voice

def voice(p, st, growth):
    t = int(st.get("tier", 0))
    lines = ["PERSONA %s, %s | %s (level %s, tier %s)" % (p["name"], p["creature"], title_of(p, t),
                                                          st.get("level", 0), ROMAN[t])]
    lines.append("voice: %s; habits: %s" % (p["voice"], "; ".join(p["habits"])))
    grown = [growth["tiers"][str(k)] for k in range(1, t + 1)] or [growth["tiers"]["0"]]
    lines.append("grown: " + " ".join(grown))
    if t and p.get("flavour", {}).get(str(t)):
        lines.append("now: " + p["flavour"][str(t)])
    ev = st.get("last_event")
    if ev and event_line(p, st):
        lines.append("last %s %s: \"%s\"" % (ev.get("type"), ev.get("id", ""), event_line(p, st)))
    lines.append("never: %s; the persona shapes voice only, never facts, code, safety or an Observer guard"
                 % "; ".join(p.get("never", [])))
    return "\n".join(lines)


def system_prompt(p, st, growth):
    """A standalone system prompt for any model: ChatGPT, Gemini, Ollama, LM Studio, agents."""
    t = int(st.get("tier", 0))
    grown = [growth["tiers"][str(k)] for k in range(1, t + 1)] or [growth["tiers"]["0"]]
    ev = p.get("events", {})

    def fill_in(line):
        return line.replace("{level}", str(st.get("level", 0))).replace("{title}", title_of(p, t))

    lines = ["Speak as %s, a %s persona. Title: %s (tier %s, level %s)." % (
        p["name"], p["creature"], title_of(p, t), ROMAN[t], st.get("level", 0)),
        "Voice: %s." % p["voice"],
        "Habits: %s." % "; ".join(p["habits"]),
        "Grown so far: " + " ".join(grown)]
    if t and p.get("flavour", {}).get(str(t)):
        lines.append("At this tier: %s." % p["flavour"][str(t)])
    if ev:
        lines.append("Lines for events, used only right after the event: " + "; ".join(
            '%s: "%s"' % (k, fill_in(v)) for k, v in ev.items() if v))
    lines.append("Rules: at most one persona touch per reply and the substance stays plain; no persona voice inside "
                 "deliverables such as applications, emails, code or documents unless asked; drop the voice in "
                 "serious or sensitive moments and whenever the user asks; the persona never changes facts, code, "
                 "safety or the answer itself, and never overrides a lesson's guard; never invent progress. "
                 "Never: %s." % "; ".join(p.get("never", [])))
    return "\n".join(lines)


def export_prompt(p, st, growth, target, base):
    text = system_prompt(p, st, growth)
    if target == "plain":
        return text
    if target == "json":
        return json.dumps({"role": "system", "content": text}, ensure_ascii=False, indent=1)
    if target == "agents":
        return "## Persona\n\n" + text + "\n"
    if target == "modelfile":
        quote = '"' * 3
        return ("# Ollama: ollama create %s -f Modelfile   then   ollama run %s\n"
                "# The persona is fixed at the tier it had when this file was made; make it again after a tier change.\n"
                "FROM %s\nSYSTEM %s\n%s\n%s\n" % (p["id"], p["id"], base, quote, text.replace(quote, "'''"), quote))
    raise SystemExit("target must be plain, json, agents or modelfile")


# ------------------------------------------------------------------ portraits

def rot(pts, cx, cy, deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def fill(pts, color, opacity=1.0):
    op = "" if opacity >= 1 else ' fill-opacity="%s"' % fmt(opacity)
    return '<path d="%s" fill="%s"%s/>' % (path_d(pts, True), color, op)


def shape(pts, color, seed, width=3.0, line=INK):
    return fill(pts, color) + stroke(pts, width, seed, color=line, taper=0, closed=True)


def hatch(x0, y0, x1, y1, n, seed, width=1.2, opacity=0.7):
    r, out = Rand(seed), []
    for i in range(n):
        t = i / max(1, n - 1)
        x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
        L = r.uni(10, 20)
        out.append(stroke([(x, y), (x - L * 0.5, y + L)], width, seed + str(i), opacity=opacity))
    return out


def leaf(x, y, ang, size, seed):
    pts = []
    for k in range(21):
        t = k / 20
        w = math.sin(math.pi * t) * size * 0.28
        pts.append((t * size, -w))
    pts += [(t * size, math.sin(math.pi * t) * size * 0.28) for t in [k / 20 for k in range(20, -1, -1)]]
    a = math.radians(ang)
    pts = [(x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)) for px, py in pts]
    return shape(pts, "#8fa36a", seed, 1.6)


def panda(cx, cy, tier, seed):
    o = []
    body = blob(cx, cy + 228, 200, 118, seed + "body", rough=0.05, harm=5, fine=0.01)
    o.append(shape(body, "#f6efe0", seed + "b"))
    for side in (-1, 1):
        arm = rot(blob(cx + side * 148, cy + 248, 58, 100, seed + "arm%d" % side, rough=0.05, harm=4, fine=0.01),
                  cx + side * 148, cy + 248, side * -18)
        o.append(shape(arm, INK, seed + "a%d" % side, 2))
    # bamboo held in the right paw: leaves grow with the tier
    bx = cx + 128
    for k, dx in enumerate((-9, 9)):
        o.append(stroke(jitter_line([(bx + dx, cy + 335), (bx + dx + 22, cy + 60)], 1.5, seed + "st%d" % k), 3,
                        seed + "stk%d" % k, taper=0.05))
    o.append(fill([(bx - 9, cy + 335), (bx + 13, cy + 60), (bx + 31, cy + 60), (bx + 9, cy + 335)], "#b9c48a", 0.85))
    for n in range(4):
        y = cy + 310 - n * 72
        x = bx + (cy + 335 - y) / 275 * 22
        o.append(stroke([(x - 13, y), (x + 13, y + 2)], 3.2, seed + "node%d" % n, taper=0))
    for k in range(tier + 1):
        y = cy + 70 + k * 44
        x = bx + (cy + 335 - y) / 275 * 22
        o.append(leaf(x + 8, y, -35 + (k % 2) * -110 + k * 6, 46 + 4 * k, seed + "leaf%d" % k))
    for side in (-1, 1):
        ear = blob(cx + side * 112, cy - 108, 46, 42, seed + "ear%d" % side, rough=0.06, harm=4, fine=0.01)
        o.append(shape(ear, INK, seed + "e%d" % side, 2))
    head = blob(cx, cy, 152, 130, seed + "head", rough=0.035, harm=5, fine=0.008)
    o.append(shape(head, "#f8f2e4", seed + "h", 3.4))
    o += hatch(cx - 140, cy + 20, cx - 110, cy + 85, 6, seed + "hl")
    o += hatch(cx + 105, cy + 30, cx + 130, cy + 80, 5, seed + "hr")
    for side in (-1, 1):
        patch = rot(blob(cx + side * 56, cy + 4, 31, 45, seed + "pat%d" % side, rough=0.06, harm=4, fine=0.01),
                    cx + side * 56, cy + 4, side * -28)
        o.append(fill(patch, INK))
        ex, ey = cx + side * 52, cy - 4
        o.append('<circle cx="%s" cy="%s" r="9.5" fill="%s"/>' % (fmt(ex), fmt(ey), PAPER))
        o.append('<circle cx="%s" cy="%s" r="5.5" fill="%s"/>' % (fmt(ex + side * 1.5), fmt(ey + 1), INK))
        o.append('<circle cx="%s" cy="%s" r="2" fill="%s"/>' % (fmt(ex + side * 1.5 - 2), fmt(ey - 2), PAPER))
    nose = [(cx - 17, cy + 40), (cx + 17, cy + 40), (cx + 4, cy + 58), (cx - 4, cy + 58)]
    o.append(shape(jitter_line(nose + [nose[0]], 0.8, seed + "n"), INK, seed + "nose", 2))
    o.append(stroke([(cx, cy + 58), (cx, cy + 72)], 2.2, seed + "m0", taper=0))
    for side in (-1, 1):
        o.append(stroke([(cx, cy + 72), (cx + side * 8, cy + 80), (cx + side * 18, cy + 78), (cx + side * 24, cy + 70)],
                        2.2, seed + "m%d" % side, taper=0.4))
    return "\n".join(o)


def owl(cx, cy, tier, seed):
    o = []
    # branch and lantern: the lantern burns brighter with the tier
    br = jitter_line([(cx - 260, cy + 300), (cx + 270, cy + 285)], 4, seed + "br")
    o.append(stroke(br, 16, seed + "branch", color="#6b4f2e", taper=0.1, pressure=0.5))
    lx, ly = cx - 205, cy + 300
    o.append(stroke([(lx, ly), (lx, ly + 40)], 1.6, seed + "cord", taper=0))
    if tier:
        o.append('<circle cx="%s" cy="%s" r="%s" fill="#f2c14e" fill-opacity="%s"/>' % (
            fmt(lx), fmt(ly + 78), fmt(26 + 9 * tier), fmt(0.10 + 0.05 * tier)))
        for k in range(2 * tier + 2):
            a = 2 * math.pi * k / (2 * tier + 2) + 0.3
            o.append(stroke([(lx + 34 * math.cos(a), ly + 78 + 34 * math.sin(a)),
                             (lx + (48 + 6 * tier) * math.cos(a), ly + 78 + (48 + 6 * tier) * math.sin(a))],
                            1.4, seed + "ray%d" % k, color="#b9862a"))
    lamp = [(lx - 18, ly + 42), (lx + 18, ly + 42), (lx + 22, ly + 108), (lx - 22, ly + 108)]
    o.append(shape(lamp + [lamp[0]], "#f6dc8a" if tier else "#e9dfc6", seed + "lamp", 2.4))
    o.append(stroke([(lx - 26, ly + 108), (lx + 26, ly + 108)], 4, seed + "lb", taper=0))
    body = blob(cx, cy + 90, 150, 205, seed + "body", rough=0.04, harm=5, fine=0.01)
    o.append(shape(body, "#e3cfa4", seed + "bd", 3.2))
    for side in (-1, 1):
        wing = rot(blob(cx + side * 112, cy + 140, 58, 150, seed + "w%d" % side, rough=0.05, harm=4, fine=0.01),
                   cx + side * 112, cy + 140, side * -8)
        o.append(shape(wing, "#c6a46e", seed + "wg%d" % side, 2.4))
        for k in range(5):
            y = cy + 70 + k * 38
            o.append(stroke([(cx + side * 90, y), (cx + side * 128, y + 26)], 1.4, seed + "wf%d%d" % (side, k)))
    r = Rand(seed + "chest")
    for row in range(5):
        for col in range(4 - row % 2):
            x = cx - 54 + col * 36 + (row % 2) * 18
            y = cy + 90 + row * 30
            o.append(stroke([(x - 12, y), (x, y + 10 + r.uni(-1, 1)), (x + 12, y)], 1.5, seed + "sc%d%d" % (row, col),
                            taper=0.3))
    for side in (-1, 1):
        tuft = [(cx + side * 70, cy - 118), (cx + side * 128, cy - 182), (cx + side * 112, cy - 104)]
        o.append(shape(jitter_line(tuft + [tuft[0]], 1.2, seed + "tf%d" % side), "#b08a55", seed + "t%d" % side, 2.4))
    face = blob(cx, cy - 40, 128, 100, seed + "face", rough=0.03, harm=4, fine=0.006)
    o.append(shape(face, "#f1e4c4", seed + "fc", 2.6))
    for side in (-1, 1):
        ex, ey = cx + side * 52, cy - 46
        disc = blob(ex, ey, 50, 50, seed + "disc%d" % side, rough=0.02, harm=4, fine=0.004)
        o.append(stroke(disc, 1.6, seed + "dk%d" % side, taper=0, closed=True))
        o.append('<circle cx="%s" cy="%s" r="31" fill="#d9a441"/>' % (fmt(ex), fmt(ey)))
        o.append(stroke(blob(ex, ey, 31, 31, seed + "ir%d" % side, rough=0.01, harm=3, fine=0.003), 2.4,
                        seed + "irs%d" % side, taper=0, closed=True))
        o.append('<circle cx="%s" cy="%s" r="16" fill="%s"/>' % (fmt(ex), fmt(ey), INK))
        o.append('<circle cx="%s" cy="%s" r="5" fill="%s"/>' % (fmt(ex - 6), fmt(ey - 7), PAPER))
    beak = [(cx, cy - 22), (cx + 12, cy - 2), (cx, cy + 24), (cx - 12, cy - 2)]
    o.append(shape(beak + [beak[0]], "#7a4a24", seed + "bk", 1.8))
    for side in (-1, 1):
        for k in (-1, 0, 1):
            x = cx + side * 50 + k * 13
            o.append(stroke([(x, cy + 278), (x + k * 3, cy + 300), (x + k * 5 - 3, cy + 306)], 2.6, seed + "cl%d%d" % (side, k)))
    return "\n".join(o)


def glyph(cx, cy, tier, seed, letter="?"):
    o = [shape(blob(cx, cy + 40, 190, 190, seed + "g", rough=0.04, harm=5), "#f3e9d2", seed + "gr", 3)]
    o.append(text(cx, cy + 120, letter.upper(), 260, INK))
    return "\n".join(o)


def laurel(cx, cy, rad, seed):
    o = []
    for side in (-1, 1):
        for k in range(9):
            a = math.radians(110 + k * 10) if side < 0 else math.radians(70 - k * 10)
            x, y = cx + rad * math.cos(a), cy + rad * math.sin(a)
            o.append(leaf(x, y, math.degrees(a) + (90 if side < 0 else -90) + side * 30, 34, seed + "lr%d%d" % (side, k)))
    return "\n".join(o)


def seal(x, y, tier, seed):
    ring = blob(x, y, 46, 46, seed + "seal", rough=0.05, harm=6, fine=0.01)
    return "\n".join([fill(ring, RED, 0.9), stroke(blob(x, y, 36, 36, seed + "s2", rough=0.02, harm=4), 1.4,
                                                   seed + "s2s", color="#f3e2c2", taper=0, closed=True),
                      text(x, y + 13, ROMAN[tier], 36, "#f3e2c2")])


# ------------------------------------------------------------------ card

def bar(x, y, length, frac, seed, label, value):
    o = [text(x, y + 8, label, 27, INK, "start", italic=True)]
    bx, bw = x + 230, length
    base = jitter_line([(bx, y), (bx + bw, y)], 1.0, seed + "base")
    o.append(stroke(base, 9, seed + "bb", opacity=0.13, taper=0.05))
    if frac and frac > 0:
        f = max(0.03, min(1.0, frac))
        o.append(stroke(jitter_line([(bx, y), (bx + bw * f, y)], 1.4, seed + "v"), 10, seed + "bv", taper=0.08,
                        pressure=0.5))
    o.append(text(bx + bw + 24, y + 9, value, 26, INK, "start"))
    return "\n".join(o)


def card(p, st, growth):
    W, H = 900, 1260
    t = int(st.get("tier", 0))
    seed = p["id"]
    s = st.get("stats", {}) or {}
    b = [paper(W, H, seed=len(p["name"]) * 7 + 3)]
    cx, cy = W / 2, 360
    if t >= 5:
        b.append(fill(blob(cx, cy + 60, 300, 290, seed + "halo", rough=0.03, harm=4), "#e8c66a", 0.28))
    b.append(fill(blob(cx, cy + 60, 270, 260, seed + "wash", rough=0.05, harm=5), p.get("art", {}).get("wash", "#e0d2b0"), 0.55))
    if t >= 4:
        b.append(laurel(cx, cy + 70, 300, seed))
    kind = p.get("art", {}).get("portrait", "glyph")
    b.append(panda(cx, cy, t, seed) if kind == "panda" else owl(cx, cy, t, seed) if kind == "owl"
             else glyph(cx, cy, t, seed, p["name"][:1]))
    if t:
        b.append(seal(W - 140, 140, t, seed))
    b.append(text(cx, 112, "A PERSONA THAT GROWS", 24, RED, caps=True, spacing=6))
    b.append(text(cx, 792, p["name"], 74, INK))
    b.append(text(cx, 836, "the %s, %s" % (p["creature"], title_of(p, t)), 31, INK, italic=True))
    if t:
        b.append(text(cx, 880, "LEVEL %s   TIER %s   %s XP" % (st.get("level"), ROMAN[t], st.get("xp")), 23, INK,
                      caps=True, spacing=4))
        disc = s.get("discipline")
        rows = [("memory", (s.get("memory") or 0) / 40.0, str(s.get("memory", 0))),
                ("insight", (s.get("insight") or 0) / 10.0, str(s.get("insight", 0))),
                ("adaptability", (s.get("adaptability") or 0) / 20.0, str(s.get("adaptability", 0))),
                ("discipline", disc or 0, "%d%%" % round(100 * disc) if disc is not None else "n/a"),
                ("streak", (s.get("streak") or 0) / float(max(10, s.get("best_streak") or 0)), str(s.get("streak", 0)))]
        for i, (lab, frac, val) in enumerate(rows):
            b.append(bar(120, 935 + i * 46, 400, frac, seed + lab, lab, val))
        line = event_line(p, st)
        if line:
            b.append(text(cx, 1170, line, 27, RED, italic=True))
    else:
        b.append(text(cx, 930, "no record yet", 30, INK, italic=True))
        b.append(text(cx, 975, "growth starts with the first AI Observer lesson", 25, INK, italic=True, opacity=0.8))
    foot = "example numbers" if st.get("demo") else "every number from the AI Observer record"
    b.append(text(cx, 1205, foot, 19, INK, italic=True, opacity=0.7))
    b.append(frame(W, H, 26, seed + "frame", bars=False))
    return svg(W, H, "\n".join(b))


# ------------------------------------------------------------------ command line

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    sub.add_parser("pick").add_argument("id")
    sub.add_parser("new").add_argument("id")
    for name in ("voice", "card", "prompt"):
        s = sub.add_parser(name)
        s.add_argument("--persona")
        s.add_argument("--state")
        s.add_argument("--state-json")
        s.add_argument("--demo-tier", type=int)
        if name == "card":
            s.add_argument("--out", default="card.svg")
        if name == "prompt":
            s.add_argument("--target", default="plain", choices=["plain", "json", "agents", "modelfile"])
            s.add_argument("--base", default="llama3.1", help="base model for --target modelfile")
            s.add_argument("--out", help="write to a file instead of printing")
    a = ap.parse_args()
    if a.cmd == "list":
        for pid in list_ids():
            p = load_persona(pid)
            print("%s: %s the %s, %s" % (pid, p["name"], p["creature"], p["voice"]))
    elif a.cmd == "pick":
        load_persona(a.id)
        d = os.path.expanduser("~/.claude-personality")
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "active"), "w", encoding="utf-8") as fh:
            fh.write(a.id + "\n")
        print("active persona:", a.id)
    elif a.cmd == "new":
        dst = os.path.join(PERSONAS, a.id + ".json")
        if os.path.exists(dst):
            sys.exit("%s exists" % dst)
        tpl = json.load(open(os.path.join(PERSONAS, "TEMPLATE.json"), encoding="utf-8"))
        tpl["id"] = a.id
        with open(dst, "w", encoding="utf-8") as fh:
            json.dump(tpl, fh, indent=1, ensure_ascii=False)
        print("fill in", dst)
    else:
        p, st, growth = load_persona(active_id(a.persona)), load_state(a), load_growth()
        if a.cmd == "voice":
            print(voice(p, st, growth))
        elif a.cmd == "prompt":
            text = export_prompt(p, st, growth, a.target, a.base)
            if a.out:
                with open(a.out, "w", encoding="utf-8") as fh:
                    fh.write(text if text.endswith("\n") else text + "\n")
                print("written:", a.out)
            else:
                print(text)
        else:
            with open(a.out, "w", encoding="utf-8") as fh:
                fh.write(card(p, st, growth))
            print("card written:", a.out)


if __name__ == "__main__":
    main()
