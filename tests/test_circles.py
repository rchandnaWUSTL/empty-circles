import json, pathlib, sys, tempfile, unittest, xml.dom.minidom
here = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(here / "scripts"))
import circles as R
EX = here / "examples" / "invented.json"

class T(unittest.TestCase):
    def setUp(s): s.d, s.p = R.load(EX); s.h = R.gaps(s.d, s.p)
    def test_counts(s): s.assertEqual(sorted(h["kind"] for h in s.h).count("name"), 2)
    def test_own_line_first(s): s.assertEqual(s.h[-1]["anchor"], "mohans-wife")
    def test_never_ask_the_dead(s): s.assertTrue(all(s.p[a]["living"] for h in s.h for a in h["ask"]))
    def test_closest_person_is_asked(s): s.assertEqual(next(h for h in s.h if h["anchor"] == "mohans-wife")["ask"][0], "mohan")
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
    def test_naming_an_in_law_just_closes_it(s): s.assertEqual(s.fill("mohans-wife", "Usha"), -1)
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

if __name__ == "__main__": unittest.main()
