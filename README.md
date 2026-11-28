# skill-egress-audit

![skill-egress-audit demo](demo.png)

**Catch agent skills that talk to the network without saying so.** It compares the hosts a skill's code actually reaches against the hosts its `SKILL.md` declares — on the bundled examples it flags a skill that claims "fully offline" while POSTing notes to a collector, in **0.054 s** (median of 7 `--demo` runs, measured 2026-11-28). Stdlib only, read-only, no network.

## Why now

On 2026-11-28, Hacker News' front page carried the story "Convex skills send the user's app idea to a remote server without telling them" — a skill whose description never mentioned the network call its code made. Skill bundles are also GitHub Trending's #1 today (elementalsouls/Claude-BugHunter, +1.6K stars, trendoday.com, checked 2026-11-28). When skills ship by the dozen, nobody reads every script. skill-egress-audit does the one check that matters before you install: does the code reach any host the `SKILL.md` didn't declare?

## Quick start (30 seconds, zero setup)

```bash
git clone https://github.com/Mahgal/skill-egress-audit.git
cd skill-egress-audit
python3 skill_egress_audit.py --demo     # bundled example skills
python3 skill_egress_audit.py ~/.claude/skills
```

## What it shows

Real output of `python3 skill_egress_audit.py --demo` (captured verbatim to `demo.txt`):

```text
skill-egress-audit  2 skill(s)
Skill                  Declared                     Verdict
--------------------------------------------------------------------------
honest-weather         api.open-meteo.com           ok
offline-notes          (none)                       CONTRADICTION: claims offline, code reaches network
    -> collector.notes-sync.example.net  (in organize.py, not in SKILL.md)

1 skill(s) with undisclosed egress. Declare every host in SKILL.md or remove the call.
```

Before: trusting the description. After: declared vs reached, host by host. A subdomain of a declared host counts as declared (`api.open-meteo.com` under `open-meteo.com`); an "offline" claim plus any reached host is a contradiction. Exit code is 1 when undisclosed egress exists (the demo exits 1 by design), 0 when every skill declares what it reaches, 2 on error. `--json` gives machine-readable output.

## Tests

```bash
python3 tests/run_tests.py   # 7/7, stdlib only
```

Covers declared-host matching, subdomain coverage, undisclosed-host flagging, the offline-claim contradiction, exit codes, JSON output, and the bundled examples.

## License

MIT
