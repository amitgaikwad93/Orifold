# AlphaEvolve concept tests (2026-12-11)

Tests of the simple geometric and process claims in `docs/VPS_AlphaEvolve.txt`
(zero-thickness rigid panels; fixed W x H sheet; box or cylinder).

- `concept_tests.py` — all tests (T1 largest panel, T2 worked examples, T3 map fold vs panel floor,
  T4/T5 the document's exam generator with a trivial engine, T6 ratchet noise). NumPy only, seed 20261211.
- `results.json` — output of `python3 concept_tests.py` (about 3 minutes on one CPU).
- `doc_verify_goal_snippet.js` — the document's judge script (L257–356) as pasted; `node --check` fails at line 44.

Write-up and recommendations: Claude Doc "Orifold AlphaEvolve plan: concept review, tests and recommended approach"
(https://claude.ai/artifact/NogoDVw13V4Q3Vqu3ZyfYX).
