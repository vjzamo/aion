# Benchmarks: latency of a verdict

What a `verify()` call costs, measured against the cheapest standard-library
equivalent, in Python and in the Rust port.

This directory measures **time, not accuracy**. Accuracy is a property of tests,
not of a stopwatch: it is covered by `aionzero/test_intake.py`, by the frozen
core's suite and by the differential goldens of `aionzero-rs`
(see [Python/Rust parity](../../docs/PARITY_PYTHON_RUST.md)). An earlier
version of this directory published an "83.3 % accuracy" figure; it came from
12 hand-written cases and was withdrawn.

## Reproduce

```bash
python3 benchmarks/ai_code_verification/bench.py           # Python, with baselines
python3 benchmarks/ai_code_verification/bench.py --rust    # + Rust port (needs cargo)
```

Nothing is written by the script. `results/` holds dated stdout captures,
redirected by hand and never edited; they are records, not gates.

## Method

- Deterministic workloads: the same texts as `aionzero-rs/tests/bench_verify.rs`.
- Warm-up, then N timed calls per workload (N chosen so each run lasts ≈0.2 s,
  minimum 20, maximum 200,000). p50 / p90 / p99 over those calls; the median is
  used for every ratio.
- The baseline is the cheapest standard-library call that does the minimum
  equivalent work (`hashlib.sha256`, `json.loads`, `ast.parse`). It is a floor,
  not a competitor: none of them returns a verdict.
- One run on one desktop. Medians moved by roughly ±30 % between runs on the
  large Python and JSON workloads while other processes were active. Read the
  ratios and the orders of magnitude, not the last digit.

## Results (2026-12-10)

Environment: Python 3.14.4 · AMD Ryzen 5 5600X 6-Core Processor. Medians in µs.

| Workload | Bytes | AION `verify` p50 | p90 | p99 | Baseline p50 | AION / baseline | Baseline |
|---|---:|---:|---:|---:|---:|---:|---|
| `prose_39B` | 39 | 3.85 | 7.69 | 11.99 | 0.44 | 8.7× | `hashlib.sha256` of the bytes |
| `json_35B` | 35 | 4.78 | 5.24 | 10.33 | 0.94 | 5.1× | `json.loads` |
| `prose_2KB` | 2,000 | 6.44 | 10.11 | 13.43 | 1.35 | 4.8× | `hashlib.sha256` of the bytes |
| `prose_20KB` | 20,000 | 29.26 | 42.37 | 56.63 | 9.49 | 3.1× | `hashlib.sha256` of the bytes |
| `prose_100KB` | 100,000 | 166.84 | 193.04 | 228.93 | 45.57 | 3.7× | `hashlib.sha256` of the bytes |
| `prose_1MB` | 1,000,000 | 1,695.63 | 1,792.05 | 1,913.60 | 483.74 | 3.5× | `hashlib.sha256` of the bytes |
| `python_100KB` | 100,000 | 49,526.64 | 51,254.12 | 51,393.92 | 25,000.84 | 2.0× | `ast.parse` |
| `json_100KB` | 101,053 | 1,992.32 | 2,296.22 | 3,805.74 | 684.80 | 2.9× | `json.loads` |
| `json_1MB` | 1,010,395 | 29,936.12 | 39,113.07 | 41,431.79 | 8,564.22 | 3.5× | `json.loads` |

| Workload | Python `verify` p50 | Rust `verify` p50 | Python / Rust | Note |
|---|---:|---:|---:|---:|---|
| `prose_39B` | 3.85 | 0.77 | 5.0× | |
| `json_35B` | 4.78 | 1.16 | 4.1× | |
| `prose_2KB` | 6.44 | 8.03 | 0.8× | |
| `prose_20KB` | 29.26 | 75.39 | 0.4× | |
| `prose_100KB` | 166.84 | 382.64 | 0.4× | |
| `prose_1MB` | 1,695.63 | 3,907.12 | 0.4× | |
| `python_100KB` | 49,526.64 | — | — | not comparable: the Rust port returns `unsupported` (it does not verify) |
| `json_100KB` | 1,992.32 | 1,678.83 | 1.2× | |
| `json_1MB` | 29,936.12 | 17,130.99 | 1.7× | |

Raw output: [results/latency-2026-12-10.txt](results/latency-2026-12-10.txt).

## How to read them

**A verification costs more than hashing, and it should.** `verify()` classifies
the text, builds a canonical form, hashes it with domain separation and returns a
structured verdict. That is 3.5–8.7× the cost of a bare `hashlib.sha256` on prose.
In absolute terms it is single-digit microseconds for a short artifact, about
1.7 ms for 1 MB of prose and about 30 ms for 1 MB of JSON.

**The Python path is dominated by the parser it delegates to.** On 100 KB of
Python the baseline `ast.parse` alone takes 25 ms; `verify()` adds `ast.unparse`,
the metadata and the hash and ends at 2.0× that. AION does not make parsing
cheap, and these numbers say nothing about a model loop: for the measured effect
on tokens and turnaround see [the E1–E5 experiments](../../docs/AION_EXPERIMENTS_E1_E5.md),
which report their own negative result.

**The Rust port wins on small artifacts, and on large JSON.** Below about 2 KB
it is 4–5× faster than Python. On large prose it is 2–3× slower, because the
port carries its own SHA-256 (zero dependencies is a hard requirement for it) at
roughly 0.26 GB/s, while `hashlib` uses OpenSSL at about 2.1 GB/s on this
machine. On large JSON it is 1.2–1.7× faster: there Python pays most of the
cost in canonicalization (`json.dumps` with sorted keys over a million-byte
document), which the port does comparatively cheaper. There is no single
break-even size; it depends on the class. `python_100KB` is not comparable: the
port returns `unsupported` for Python sources, and an "unsupported" is not a
verification.

## What is not compared

- **No head-to-head against other tools** (linters, type checkers, other
  provenance schemes) has been run. There is no accuracy comparison to show.
- Single process, single machine, CPython 3.14 on x86-64 Linux. No numbers for
  Windows, macOS, other interpreters, concurrent load, memory or cold start.
- The MCP server adds stdio transport on top; it is measured separately in
  [the MCP document](../../docs/AION_F7_MCP.en.md).
