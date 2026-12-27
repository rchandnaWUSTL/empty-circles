import json, pathlib, sys, tempfile, unittest, xml.dom.minidom
here = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(here / "scripts"))
import circles as R
EX = here / "examples" / "invented.json"

class T(unittest.TestCase):
    def setUp(s): s.d, s.p = R.load(EX); s.h = R.gaps(s.d, s.p)
    def test_counts(s): s.assertEqual(sorted(h["kind"] for h in s.h).count("name"), 2)
    def test_own_line_first(s): s.assertEqual(s.h[-1]["anchor"], "ravis-wife")
    def test_never_ask_the_dead(s): s.assertTrue(all(s.p[a]["living"] for h in s.h for a in h["ask"]))
    def test_closest_person_is_asked(s): s.assertEqual(next(h for h in s.h if h["anchor"] == "ravis-wife")["ask"][0], "ravi")
    def test_message_has_no_guess(s): s.assertIn("what were the names of your parents?", R.message(s.p, s.h, "asha"))
    def test_draw_is_valid_and_complete(s):
        svg = R.draw(R.picture(s.d, s.p, s.h)); xml.dom.minidom.parseString(svg)
        s.assertEqual(svg.count('class="full"'), len(s.p) + sum(h["kind"] == "parent" for h in s.h))
        s.assertEqual(svg.count('class="no"'), len(s.h))
    def fill(s, anchor, name):
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t, "f.json"); f.write_text(EX.read_text()); n = next(h["no"] for h in s.h if h["anchor"] == anchor)
            R.main([str(f), "fill", str(n), name, "--said-by", "Asha"]); d, p = R.load(f)
            s.assertEqual([q["source"] for q in p.values() if q["name"] == name], ["Asha"]); return len(R.gaps(d, p)) - len(s.h)
    def test_naming_an_ancestor_opens_two_more(s): s.assertEqual(s.fill("devs-father", "Gopal"), 1)
    def test_naming_an_in_law_just_closes_it(s): s.assertEqual(s.fill("ravis-wife", "Usha"), -1)
    def test_adding_a_missing_parent(s): s.assertEqual(s.fill("tom", "Frank"), 1)
    def test_no_questions_about_strangers_parents(s): s.assertFalse(any("their" in R.called(s.p, h) for h in s.h))
    def test_kin_words(s):
        s.assertEqual(R.kin("chacha"), "father's younger brother"); s.assertEqual(R.kin("Mamaji"), "mother's brother")
        s.assertEqual(R.kin("phupha"), "father's sister's husband"); s.assertIn("Ask", R.kin("uncle")); s.assertIsNone(R.kin("zzz"))
    def test_colour_sides(s): q = R.sides(s.p, "nina"); s.assertEqual((q["asha"], q["ruth"], q.get("nina")), (0, 1, None))
    def test_a_name_needs_a_witness(s):
        with s.assertRaises(SystemExit): R.fill(s.d, s.p, s.h, 1, "Somebody", " ")
    def test_broken_link_is_refused(s):
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t, "f.json"); f.write_text('{"root":"a","people":[{"id":"a","parents":["ghost"]}]}')
            with s.assertRaises(SystemExit): R.load(f)

    def people(s, *rows):
        return {r["id"]: {"name": r["id"], "parents": [], "partners": [], "living": None, **r} for r in rows}
    def test_year(s): s.assertEqual([R.year(x) for x in (1897, "about 1897", "1897-04-02", None, "unknown", "12345")], [1897] * 3 + [None] * 3)
    def test_impossible_dates(s):
        p = s.people(dict(id="mum", born=1900, died=1930), dict(id="kid", born=1910, parents=["mum"]), dict(id="late", born=1935, parents=["mum"]), dict(id="old", born=1800, died=1990))
        text = " / ".join(R.impossible(p)); s.assertEqual(len(R.impossible(p)), 3)
        for w in ("too young", "after mum died", "lived 190 years"): s.assertIn(w, text)
    def test_child_born_months_after_a_father_died_is_fine(s):
        s.assertEqual(R.impossible(s.people(dict(id="dad", born=1900, died=1930), dict(id="kid", born=1931, parents=["dad"]))), [])
    def test_own_ancestor(s): s.assertIn("own ancestor", R.impossible(s.people(dict(id="a", parents=["b"]), dict(id="b", parents=["a"])))[0])
    def test_weakest_link_first(s):
        w = R.weakest(s.d, s.p); s.assertEqual(w[0][0], max(x[0] for x in w)); s.assertNotIn("Tom", [x[1] for x in w])   # he is alive and can say who his mother is
        s.p["leela"]["living"] = s.p["nina"]["living"] = False; w = R.weakest(s.d, s.p)
        s.assertIn((5, "Leela", "Asha and Dev"), w)   # her parents are married to each other, so both links must be cut
        for q in s.p.values(): q["record"] = True
        s.assertEqual(R.weakest(s.d, s.p), [])
    def test_unknown_is_not_dead(s):
        d = {"root": "a", "people": [{"id": "a", "name": "A"}]}
        with tempfile.TemporaryDirectory() as t:
            f = pathlib.Path(t, "f.json"); f.write_text(json.dumps(d)); s.assertIsNone(R.load(f)[1]["a"]["living"])
    def test_no_names_means_none(s):
        svg = R.draw(R.picture(s.d, s.p, s.h), labels=False)
        for q in s.p.values(): s.assertNotIn(q["name"] or "~", svg); s.assertNotIn(f'"{q["id"]}"', svg)

    def test_nobody_is_asked_the_same_thing_twice(s):
        m = R.message(s.p, s.h, "asha"); s.assertIn("Dev's parents", m); s.assertNotIn("the parent of Dev", m)
    def test_a_missing_mother_is_called_your_parent(s):
        p = s.people(dict(id="kid", name="Kid", living=True, parents=["dad", "mum"]), dict(id="dad", name="Dad", partners=["mum"], living=False), dict(id="mum", name=None, living=False))
        h = R.gaps({"root": "kid"}, p); m = R.message(p, h, "kid"); s.assertIn("the name of your other parent?", m); s.assertNotIn("husband", m)

if __name__ == "__main__": unittest.main()
