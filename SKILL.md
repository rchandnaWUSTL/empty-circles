---
name: empty-circles
description: Finds the people nobody in the family can name, draws them as empty circles, and writes the message to the living relative most likely to know. Use when someone wants to start or grow a family tree, has gaps in one, or wants to ask a grandparent the right questions. Understands Hindi and Urdu kin words. Works alone or beside any archive-research skill.
---

# Empty circles

Archives are open next year. Your oldest relative may not be. Ask people first, then search.

You need Python 3.10 or newer and nothing else. Work in the family's own folder, never in this one.

## Start

1. No tree yet? Ask who they are, who their parents and grandparents are, and who is the oldest person they can still call. Ask one or two questions at a time. Write the answers to `family.json` (the shape is at the top of `scripts/circles.py`).
2. `python3 scripts/circles.py family.json gaps` lists every empty circle, the nearest ones on their own line first, and who to ask about each.
3. `python3 scripts/circles.py family.json draw tree.svg` draws the tree. Turn it into a PNG if it will be sent by phone.
4. `python3 scripts/circles.py family.json ask <id>` writes the message for one relative. **Show it to the person. They send it, not you.**
5. When the answer comes back: `fill <number> "Name" --said-by "Who"`. Run `gaps` again. New names open new circles.
6. `check` lists dates that can't be right, links nobody has a record for, and people who may still be living. Run it after every batch of new names.

## Rules

- **Send the picture with the questions.** An empty circle is easier to answer than a form, and people correct a drawing without being asked.
- **At most five questions.** Never suggest the answer. Ask "what was her name?", not "was it Maria?".
- **A name needs a witness.** Every person has a `source`: who said it, or which page. The script refuses a name without one.
- **What a relative says is evidence, not proof.** Keep it, and say who said it. Look for a record that agrees.
- **The same name is not the same person.** Two facts have to agree before you attach a record. If three men share the initials, keep all three as leads and attach none.
- **An empty circle is a fine answer.** Never fill one to make the tree look finished.
- **A wrong date is a question, not a verdict.** Don't throw someone out over a date alone. Ask which record is wrong.
- **Fix the link that holds up the most people first.** `check` puts it at the top. Everything behind an unproven link is unproven too.
- **Living people stay private.** If nobody knows whether someone has died, treat them as living. For a picture that leaves the family, use `draw tree.svg --no-names`. No birthdays, addresses or photos of living people in anything shared. If a subject hurts, drop it.

## Uncle is not a relationship

English has one word where many languages have five. Don't store "uncle". Ask which side.

`python3 scripts/circles.py chacha kin` prints `father's younger brother`. *Mama* is your mother's brother. *Phupha* is your father's sister's husband. The word already contains the path, so use it to place the person. Families and regions differ, and people also say *chacha* to a family friend, so check once.

## Families from South Asia

There is usually no name index and no parish register. Before the archives, ask for:

- the **village**, not the city, and what the district was called then
- the **gotra** or clan, and the family deity's temple
- which **side of the 1947 border** they came from, and where they went first
- who last went to **Haridwar**, Gaya, Nashik or Kurukshetra for the family, and the priest's name. Some priests keep family registers by village
- school and job records: old university calendars, civil lists and gazettes on archive.org print names, fathers' names and home towns

For record sources, use [indian-south-asian-genealogy](https://github.com/ItIsCuthNotCup/genealogy-agent-skills/tree/main/indian-south-asian-genealogy). For many agents at once, use [paper-trail](https://github.com/nachoiacovino/skills/tree/main/skills/paper-trail).
