# empty-circles

Finds the people nobody in your family can name, draws them as empty circles, and writes the message to the living relative most likely to know.

![An invented family with eight empty circles](examples/invented.png)

## Send this to your agent

> Read https://github.com/rchandnaWUSTL/empty-circles, then ask me one question: who is the oldest relative I can still call?

## Or run it yourself

Python 3.10 or newer, nothing to install.

```
python3 scripts/circles.py examples/invented.json gaps
python3 scripts/circles.py examples/invented.json draw tree.svg
python3 scripts/circles.py examples/invented.json ask asha
python3 scripts/circles.py examples/invented.json check   # impossible dates, unproven links
python3 scripts/circles.py examples/invented.json draw tree.svg --no-names
python3 scripts/circles.py chacha kin
```

`fill` writes an answer down, and refuses a name unless you say who told you.

It never sends anything. You do that.

## Add your language

Kin words live in one dictionary, `KIN`, in `scripts/circles.py`. It has Hindi and Urdu now. If your language says which side an uncle is on, please add it.

## Use it with

- [paper-trail](https://github.com/nachoiacovino/skills/tree/main/skills/paper-trail) for running many research agents
- [genealogy-agent-skills](https://github.com/ItIsCuthNotCup/genealogy-agent-skills) for archives, including a South Asian one

## Tests

`python3 tests/test_circles.py`

MIT license. The example family is invented. Keep your own `family.json` out of any public repo.
