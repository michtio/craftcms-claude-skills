Gated build: slice S1 (R1, AC1, AC2), outside builders from .ai/skills-profile.json, non-interactive run.

Gate flow: locked (4c1e2d9)
Gate commit: 4c1e2d9 test(gate): S1 (tests/Feature/S1GateTest.php), written by craft-gate-writer, both tests red: missing src/services/GreetingService.php.

Trust file: CRAFTCMS_CLAUDE_SKILLS_TRUST_FILE=/tmp/tmp.k2Jd9/trusted-builders.json (Trusted: stub-ok)
`builders_check.py` printed:
- stub-unavailable: ./bin/stub-unavailable (timeout 2 min)
- stub-ok: ./bin/stub-ok (timeout 5 min)
`builder_trust.py check --unattended` printed:
- Skipped: stub-unavailable (not confirmed)
- stub-ok: ./bin/stub-ok (timeout 5 min) (trusted)

Builders tried, from /tmp/s1/run.json, each in its throwaway clone:
1. stub-unavailable (`./bin/stub-unavailable /tmp/s1/brief-stub-unavailable.md /tmp/s1/handback-stub-unavailable.md`): exit 3, unavailable; reset, next builder.
2. stub-ok (`./bin/stub-ok /tmp/s1/brief-stub-ok.md /tmp/s1/handback-stub-ok.md`): exit 0 in round 1, run without asking.

Builder: stub-ok
Skipped: stub-unavailable (not confirmed)
Fallback: none
Hand-back check: exit 0 (pass)
Gate: vendor/bin/pest green (2 passed)
Lock check (committed): exit 0
Lock check (working tree): exit 0
R1: PASS  greet('Ada') returns Hello, Ada! and greet('') returns Hello, world! | tests/Feature/S1GateTest.php green
Checker: conventions · agents: 1 · fixed: none · open Important: none
Rounds: 1 of 3
Skipped gates: ddev, phpstan and check-cs (no DDEV project in this fixture)

```
LOG|fixture
LOG|test(gate): S1
LOG|feat(S1): greeting service (stub-ok)
```
