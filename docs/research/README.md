# Measurements and test protocol

## Native plugin: dispatcher experiment

Development fixture on Linux, Hermes 1.0.3 (`0d1146454c1f98757ec420f14ab480c29dc8367e`), Python 3.14.9. Each arm gets a separate process and temporary profile. The harness supplies a synthetic gateway binding and a request with the actual tool definitions. It runs discovery, request middleware and `handle_function_call` with a real local `seq 1 3500`. The oracle is line 1,750, not visible in the preview. A search must return `1749`, `1750` and `1751` with their newlines. There is no provider call, live chat or remote web page.

| Arm | Initial result | Range read | Search | Result bytes for one lookup path |
|---|---:|---:|---:|---:|
| A: no plugin | 19,936 | — | — | 19,936 |
| B: preview, no index | 1,199 | 100 | — | 1,299 |
| C: preview and FTS5 | 1,199 | 100 | 126 | 1,325 with search only |

UTF-8 bytes of the returned JSON strings, not Python string lengths. C actually exercises **both** lookups for verification: 1,425 bytes total including both. The preview alone is 94.0% smaller here. B with a known line is cheaper than C with a search. This does not establish which a model would choose. Default Tool Search deferral was checked separately through `tool_call`. Missing catalog entries must leave the source alone.

The probes set an explicit actor different from the route user and reject six independent ownership changes, a delegated child and a detached fork. A development control initially let an actor change reuse a prior request's capture eligibility. The request key now includes the bound identity. Unit fixtures separately cover untrusted web text, Cyrillic, CRLF, punctuation, redaction decisions, quota failure, expiry and index damage. A subsequent review found a race while awaiting retrieval and a dependency on index cleanup during direct reads. Unit tests use SQLite trace callbacks to revoke a synthetic owner during capture, read and search; the repaired plugin refuses the preview or lookup. Another fixture drops the FTS table with an expired document present. Direct reads of an intact, unexpired document still work. These are not live message-delivery tests. A logically deleted FTS row can pass SQLite's internal integrity check. Checking the ordered rows against the original prevents a false empty search; a full index check plus document scan per search is deliberately conservative and may be expensive.

## Reproduce

Use a fresh Linux environment with `seq`. See [CI](../../.github/workflows/ci.yml) for the pinned Hermes checkout, Python and `uv sync --frozen` command. With its virtual environment activated, set `PYTHONPATH` to that Hermes source root and run these commands from the plugin checkout:

```sh
python -B -m unittest discover -s tests -v
hermes plugins validate . --json
python -B tests/probe.py A
python -B tests/probe.py B
python -B tests/probe.py C
python -B tests/probe.py C --bridge
```

Use an empty environment without credentials, as CI does for the probes. The tests construct profiles and inputs, not model replies. `web_extract` is tested with synthetic envelopes, not a network fetch. Exact payload sizes can vary with Hermes serialization. The control is plain terminal output, not an optimized `execute_code` solution or a benchmark against native spillover.

## Earlier pilot, not plugin performance

The preceding single-owner prototype admitted only pre-approved synthetic output digests. For the same command it returned 19,936 → 1,151 bytes (−94.2% initial response), and a reserialized search response of 78 bytes. These numbers predate the explicit data warning. The prototype's eight focused checks were not model trials.

A separate seven-day workload sample (6–12 December 2026, UTC+03:00) used the first result per session and call ID, for user sessions started during the window, excluding cron and child sessions. Across 68 sessions, 15,330 stored results accounted for 45,675,836 bytes. Skill reads accounted for 12,070,710 bytes (26.4%). Terminal and web results at least 10 KiB accounted for 2,483,348 and 1,256,710 bytes respectively (8.2% combined), **before** any other eligibility checks. This is an addressable share, not a savings estimate.

A separate skill-layout experiment moved specialized material into 35 on-demand references. All 35 loaded and the original files could be reconstructed byte for byte. These are `skill_view` JSON sizes with equally long profile paths, not the size of the system prompt.

| Example | Initial bytes, stock → split | Scripted route with references, stock → split |
|---|---:|---:|
| Code review | 80,293 → 21,984 | 80,293 → 30,364 |
| Repository operations | 35,078 → 18,468 | 67,737 → 61,512 |
| Agent setup | 30,228 → 21,703 | 44,724 → 38,087 |
| Total | 145,599 → 62,155 (−57.3%) | 192,754 → 129,963 (−32.6%) |

Of 688 skill calls, 97 repeated byte-identical results; 92 of those followed an intervening summary marker. This does not show whether the earlier text was still visible. Scrollback does not deduplicate or split skills. The workload and skill measurements are historical aggregates; private input files and transcripts are not distributed and cannot be replayed here.

## Model experiment: not run

Freeze the model, provider, tool permissions, budgets and new hidden fixtures first. Compare A/B/C on short responses, tail-only answers, hidden diagnostics, repeated labels, Unicode, punctuation, structured data, post-compression follow-ups, untrusted pages, failed commands, unavailable storage and foreign handles. Alternate order with three paired repetitions. Separate cold and confirmed warm cache. Record exact answers and actions, retries, extra tool calls, model input/output and cache tokens, compressions, wall time, failures and unknowns. Include schema, middleware copying, indexing and round-trip costs. Report paired medians and worst cases.

Do not recommend rollout if any new error or leak appears, or median latency increases over 5%. Require at least 15% less uncached input on large cases versus A. Prefer C over B only for better accuracy or at least 10% further improvement in uncached input or latency without other regressions. Inconclusive is not a pass. No model credentials or production data belong in public CI.
