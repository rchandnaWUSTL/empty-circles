#!/usr/bin/env python3
"""Find the people nobody can name, draw them as empty circles, and ask the relative who would know.

family.json: {"root": "me", "people": [{"id": "me", "name": "Sam", "parents": ["mum", "dad"],
              "partners": [], "born": null, "died": null, "living": true, "source": "me", "record": false}, ...]}
"record" is true once a document, not only a relative, shows who this person's parents are.
Leave "living" out when nobody knows. The person is then treated as living, so nothing private slips out.
A person with no name is a known gap: "she had a brother, nobody remembers his name".
"""
import argparse, collections, html, json, math, pathlib, re, sys

PAPER, INK = "#F2C9BF", "#5B2333"
COLOURS = ["#A63A3A", "#2F6F73", "#5B2333", "#D08C1D"]   # one side, the other side, neutral


# Hindi and Urdu kin words are typed edges. English "uncle" covers five of them.
# P parent, F father, M mother, B brother, Z sister, H husband, W wife, S son, D daughter. "e" elder, "y" younger.
KIN = {
    "dada": "FF",    "dadi": "FM",     "nana": "MF",    "nani": "MM",
    "tau": "FeB",    "taya": "FeB",    "tai": "FeBW",
    "chacha": "FyB", "chachi": "FyBW", "bua": "FZ",     "phupha": "FZH",
    "mama": "MB",    "mami": "MBW",    "mausi": "MZ",   "masi": "MZ",
    "mausa": "MZH",  "masa": "MZH",    "bhabhi": "BW",  "jija": "ZH",
    "jeth": "HeB",   "devar": "HyB",   "nanad": "HZ",
    "sala": "WB",    "sali": "WZ",     "bahu": "SW",    "damad": "DH",
    "sasur": "HF or WF",               "saas": "HM or WM",
}
WORDS = {"F": "father", "M": "mother", "B": "brother", "Z": "sister", "H": "husband", "W": "wife", "S": "son", "D": "daughter", "e": "elder ", "y": "younger "}
VAGUE = {"uncle", "aunt", "aunty", "auntie", "cousin", "grandmother", "grandfather", "grandma", "grandpa", "in-law"}


def kin(word):
    """'chacha' -> "father's younger brother". 'uncle' -> a question to ask."""
    w = word.lower().removesuffix("ji").strip()
    if w in VAGUE: return f"'{w}' could be several people. Ask: through your mother or your father?"
    if w not in KIN: return None
    def path(p):
        out, age = [], ""
        for c in p:
            if c in "ey": age = WORDS[c]
            else: out.append(age + WORDS[c]); age = ""
        return "'s ".join(out)
    return " or ".join(path(p) for p in KIN[w].split(" or "))


def load(path):
    d = json.loads(pathlib.Path(path).read_text())
    people = {p["id"]: {"parents": [], "partners": [], "name": None, "living": None, **p} for p in d["people"]}
    if len(people) != len(d["people"]):
        sys.exit("two people share an id")
    for p in people.values():
        for q in p["parents"] + p["partners"]:
            if q not in people:
                sys.exit(f"{p['id']} points to {q}, who is not in the file")
    if d.get("root") not in people:
        sys.exit("root must be the id of somebody in the file")
    return d, people


def links(people):
    """Undirected graph: parent, child, partner."""
    g = collections.defaultdict(set)
    for p in people.values():
        for q in p["parents"] + p["partners"]:
            g[p["id"]].add(q); g[q].add(p["id"])
    return g


def distance(g, start):
    seen, todo = {start: 0}, collections.deque([start])
    while todo:
        a = todo.popleft()
        for b in sorted(g[a]):
            if b not in seen:
                seen[b] = seen[a] + 1; todo.append(b)
    return seen


def generations(people, root):
    """Generation of everyone: 0 is the root's, negative is older."""
    kids = collections.defaultdict(list)
    for p in people.values():
        for q in p["parents"]:
            kids[q].append(p["id"])
    level, todo = {root: 0}, collections.deque([root])
    while todo:
        a = todo.popleft()
        near = [(q, -1) for q in people[a]["parents"]] + [(k, 1) for k in kids[a]]
        near += [(q, 0) for q in people[a]["partners"]] + [(b, 0) for b in people if a in people[b]["partners"]]
        for b, step in near:
            if b not in level:
                level[b] = level[a] + step; todo.append(b)
    return level


def gaps(d, people):
    """Every empty circle, most useful first, with the living relatives closest to it."""
    g, level, out = links(people), generations(people, d["root"]), []
    from_root = distance(g, d["root"])
    holes = [(p["id"], "name", p["id"]) for p in people.values() if not p["name"]]
    # Parents nobody has written down. Only blood lines: a partner's parents are another tree.
    line, todo = {d["root"]}, [d["root"]]
    while todo:
        for q in people[todo.pop()]["parents"]:
            if q not in line:
                line.add(q); todo.append(q)
    for i in sorted(line):
        if not people[i]["name"]: continue   # name them first, then ask who their parents were
        holes += [(f"{i}^{n}", "parent", i) for n in range(len(people[i]["parents"]) + 1, 3)]
    for hole, kind, anchor in holes:
        near = distance(g, anchor)
        ask = sorted((near[p["id"]], level.get(p["id"], 0), p["id"]) for p in people.values()
                     if p["living"] and p["name"] and p["id"] in near and p["id"] != anchor)
        if kind == "parent" and people[anchor]["living"] and people[anchor]["name"]:
            ask.insert(0, (0, level.get(anchor, 0), anchor))
        out.append(dict(slot=hole, kind=kind, anchor=anchor, level=level.get(anchor, 0) - (kind == "parent"),
                        far=from_root.get(anchor, 99), ask=[a[2] for a in ask[:3]]))
    # A dead end on your own line stops everything behind it, so those come first, nearest first.
    out.sort(key=lambda h: (h["anchor"] not in line, h["far"], h["slot"]))
    return [dict(h, no=n) for n, h in enumerate(out, 1)]


def called(people, h, to=None):
    """A plain description of the missing person, from people who are known."""
    a = people[h["anchor"]]
    if h["kind"] == "parent":
        have = [people[q]["name"] for q in a["parents"] if people[q]["name"]]
        return ("your " if h["anchor"] == to else f"{a['name']}'s ") + ("other parent" if have else "parents")
    if to and a["id"] in people[to]["parents"]:
        return "your other parent" if any(people[q]["name"] for q in people[to]["parents"]) else "your parents"
    kids = [p["name"] for p in people.values() if a["id"] in p["parents"] and p["name"]]
    mates = [people[q]["name"] for q in a["partners"] if people[q]["name"]]
    mates += [p["name"] for p in people.values() if a["id"] in p["partners"] and p["name"]]
    folks = [people[q]["name"] for q in a["parents"] if people[q]["name"]]
    if mates: return f"{mates[0]}'s husband or wife"
    if kids: return f"the parent of {' and '.join(kids[:2])}"
    if folks: return f"{folks[0]}'s child"
    return "somebody we only know existed"


def message(people, holes, who, most=5):
    mine, seen = [], set()
    asked = {h["anchor"] for h in holes if h["kind"] == "parent" and who in h["ask"]}
    for h in holes:
        text = called(people, h, who)
        # "Dev's parents" already covers the unnamed father Dev shares with a brother
        if h["kind"] == "name" and any(h["anchor"] in people[a]["parents"] for a in asked): continue
        if who in h["ask"] and text not in seen:
            seen.add(text); mine.append((h["no"], text))
    if not mine:
        return None
    lines = [f"Hi {people[who].get('call') or people[who]['name']},", "", "I'm putting our family tree together and I'd love your help.",
             "Here's what I have so far. The empty circles are people whose names I don't know yet.", ""]
    lines += [f"{n}. what was the name of {t}?" if "parents" not in t else f"{n}. what were the names of {t}?"
              for n, t in mine[:most]]
    lines += ["", "Rough guesses are fine. A voice note is fine too. If a name comes with a story, I want the story."]
    return "\n".join(lines)


def sides(people, root):
    """Which of the root's parents each person hangs off, for colour. The root and their siblings stay neutral."""
    g, out = links(people), {}
    for n, start in enumerate(people[root]["parents"][:2]):
        for i in distance({a: g[a] - {root} - set(people[root]["parents"]) if a == start else g[a] - {root} for a in people}, start):
            out.setdefault(i, n)
    return out


def draw(rows, size=(1600, 1000), most=17, labels=True):
    """rows: oldest generation first, each a list of dicts id, name, no (number when empty), side."""
    W, H = size; split = []
    for row in rows:
        n = math.ceil(len(row) / most) or 1; k = math.ceil(len(row) / n)
        split += [row[i:i + k] for i in range(0, len(row), k)]
    step = min(W * .84 / max(len(r) for r in split), H * .8 / len(split), 130); r = step * .39
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Jost,Futura,Century Gothic,sans-serif" text-anchor="middle">',
         f'<rect width="{W}" height="{H}" fill="{PAPER}"/>']
    for y, row in enumerate(split):
        cy = H / 2 + (y - (len(split) - 1) / 2) * step
        for x, p in enumerate(row):
            cx = W / 2 + (x - (len(row) - 1) / 2) * step; i = html.escape(p["id"]) if labels else ""; full = p.get("name")
            o.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="{INK}" stroke-width="{max(1.5, r * .07):.1f}"/>')
            o.append(f'<circle class="full" data-id="{i}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r + 1:.1f}" fill="{COLOURS[p.get("side", 2) % len(COLOURS)]}"' + ('/>' if full else ' style="opacity:0"/>'))
            if not full and p.get("no"): o.append(f'<text class="no" x="{cx:.1f}" y="{cy + r * .27:.1f}" font-size="{r * .75:.1f}" font-weight="600" fill="{INK}">{p["no"]}</text>')
            if full and labels:
                t = full.split()[0]; o.append(f'<text x="{cx:.1f}" y="{cy + r * .15:.1f}" font-size="{min(r * .5, r * 2.9 / max(1, len(t))):.1f}" font-weight="600" fill="#fff">{html.escape(t)}</text>')
    return "\n".join(o + ["</svg>"])


def picture(d, people, holes):
    """Rows for draw(): oldest generation at the top."""
    level, by, side = generations(people, d["root"]), collections.defaultdict(list), sides(people, d["root"]); no = {h["slot"]: h for h in holes}
    for i, p in people.items():
        by[level.get(i, 0)].append(dict(id=i, name=p["name"], no=no.get(i, {}).get("no"), side=side.get(i, 2)))
    for h in holes:
        if h["kind"] == "parent": by[h["level"]].append(dict(id=h["slot"], name=None, no=h["no"], side=side.get(h["anchor"], 2)))
    return [by[k] for k in sorted(by)]


def year(v):
    """1897, "about 1897" and "1897-04-02" all give 1897. Anything without a year gives None."""
    m = re.search(r"(?<!\d)(1\d{3}|20\d{2})(?!\d)", str(v or ""))
    return int(m[1]) if m else None


def impossible(people):
    """Dates that can't be right. Each one is a question, not a reason to throw somebody out."""
    out = []
    for p in people.values():
        n, b, x = p["name"] or p["id"], year(p.get("born")), year(p.get("died"))
        if x and p["living"]: out.append(f"{n} is marked living but died in {x}")
        if b and x and x < b: out.append(f"{n} died in {x}, before being born in {b}")
        if b and x and x - b > 105: out.append(f"{n} lived {x - b} years")
        for q in (people[i] for i in p["parents"]):
            m, qb, qx = q["name"] or q["id"], year(q.get("born")), year(q.get("died"))
            if b and qb and b - qb < 14: out.append(f"{m}, born {qb}, is too young to be a parent of {n}, born {b}")
            if b and qb and b - qb > 75: out.append(f"{m} was {b - qb} when {n} was born")
            if b and qx and b > qx + 1: out.append(f"{n} was born in {b}, after {m} died in {qx}")
        if p["id"] in ancestors(people, p["id"]): out.append(f"{n} is their own ancestor")
        if len(p["parents"]) > 2: out.append(f"{n} has {len(p['parents'])} parents. Keep the birth parents here and put adoption in a note")
    return out


def ancestors(people, start):
    seen, todo = set(), list(people[start]["parents"])
    while todo:
        a = todo.pop()
        if a not in seen: seen.add(a); todo += people[a]["parents"]
    return seen


def weakest(d, people):
    """Links with no record behind them and nobody living to vouch, and how many people fall off the tree if each one is wrong."""
    g, out = links(people), []
    for p in people.values():
        if p.get("record") or p["living"] or not p["parents"]: continue   # the living can vouch for their own parents
        # Cut both parents at once. Cutting one proves nothing: the other parent still holds the family on.
        up = set(p["parents"]); cut = {k: v - (up if k == p["id"] else {p["id"]} if k in up else set()) for k, v in g.items()}
        lost = len(people) - len(distance(collections.defaultdict(set, cut), d["root"]))
        if lost: out.append((lost, p["name"] or p["id"], " and ".join(people[q]["name"] or "someone unnamed" for q in p["parents"])))
    return sorted(out, key=lambda x: (-x[0], x[1], x[2]))


def fill(d, people, holes, number, name, said_by):
    h = next((h for h in holes if h["no"] == number), None)
    if not h: sys.exit(f"there is no empty circle {number}")
    if not name.strip() or not said_by.strip(): sys.exit("a name needs a person who said it")
    raw = {p["id"]: p for p in d["people"]}
    if h["kind"] == "name":
        raw[h["anchor"]].update(name=name, source=said_by)
        return h["anchor"]
    new = name.lower().replace(" ", "-"); n = 2; base = new
    while new in raw: new = f"{base}-{n}"; n += 1
    d["people"].append(dict(id=new, name=name, parents=[], partners=list(raw[h["anchor"]].get("parents", [])), source=said_by))
    raw[h["anchor"]].setdefault("parents", []).append(new)
    return new


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0]); a.add_argument("family", help="family.json, or a kin word when the command is kin")
    s = a.add_subparsers(dest="do", required=True); s.add_parser("gaps", help="list the empty circles and who to ask")
    x = s.add_parser("draw", help="draw the tree"); x.add_argument("out"); x.add_argument("--no-names", action="store_true", help="circles only, for sharing outside the family")
    s.add_parser("check", help="impossible dates, links with no record, and people who may be living")
    s.add_parser("kin", help="turn a word like chacha into a relationship")
    x = s.add_parser("ask", help="write the message for one relative"); x.add_argument("who")
    x = s.add_parser("fill", help="write down an answer"); x.add_argument("number", type=int); x.add_argument("name"); x.add_argument("--said-by", required=True)
    v = a.parse_args(argv)
    if v.do == "kin":
        return print(kin(v.family) or f"I don't know {v.family}. Ask what it means and write that down.")
    d, people = load(v.family); holes = gaps(d, people)
    if v.do == "gaps":
        print(f"{sum(bool(p['name']) for p in people.values())} people, {len(holes)} empty circles")
        for h in holes: print(f"  {h['no']:>2}  {called(people, h):<34} ask {people[h['ask'][0]]['name'] if h['ask'] else 'nobody left: try records'}")
    elif v.do == "draw":
        pathlib.Path(v.out).write_text(draw(picture(d, people, holes), labels=not v.no_names)); print("drew", v.out)
    elif v.do == "check":
        bad, weak = impossible(people), weakest(d, people); unsure = [p["name"] for p in people.values() if p["name"] and p["living"] is None]
        print(f"{len(bad)} impossible" + "".join(f"\n  {b}" for b in bad))
        print(f"{len(weak)} links with no record and nobody living to vouch for them, biggest first" + "".join(f"\n  {n:>3} {'people depend' if n > 1 else 'person depends'} on {a} being the child of {b}" for n, a, b in weak[:10]))
        print(f"{len(unsure)} people nobody is sure about, so treat them as living" + (": " + ", ".join(unsure) if unsure else ""))
    elif v.do == "ask":
        if v.who not in people: sys.exit(f"nobody has the id {v.who}")
        print(message(people, holes, v.who) or f"{people[v.who]['name']} isn't the best person for any empty circle")
    else:
        new = fill(d, people, holes, v.number, v.name, v.said_by); pathlib.Path(v.family).write_text(json.dumps(d, indent=1, ensure_ascii=False))
        after = gaps(*load(v.family)); print(f"{v.number} is {v.name}, says {v.said_by}. {len(after)} empty circles now")


if __name__ == "__main__":
    main()
