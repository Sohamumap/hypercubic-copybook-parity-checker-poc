# COBOL copybook parity checker

**An independent proof of concept for Hypercubic, built by Soham Umap ([Narrator Systems](https://narrator.systems)).**

> I am not affiliated with Hypercubic. I read your public site and launch post, worked out a problem I think you are likely to face as you grow, and built a small working answer to it. Everything here runs on made-up sample data. Nothing comes from your systems.

## What I understand you do

Hypercubic is building an AI-native platform to operate and modernise mainframe systems built on COBOL, JCL, z/OS, CICS and Db2, with Hopper (an agentic IDE), HyperLoop (modernisation with continuous verification), HyperDocs and HyperTwin.

## The problem I think you face

The hardest part of a mainframe rewrite is proving the new system behaves exactly like the old one. Legacy jobs write fixed-width EBCDIC files with packed decimal (COMP-3) and zoned signed numbers, so a naive comparison misses the bugs that matter: a balance that drifts by one cent because the new code used floating point, a name cut short by a wrong field length, or a record that silently disappears. Customers will only trust AI-written modernisation if every run comes with field-level evidence of parity.

## What this proof of concept does

- Parses a real-style COBOL copybook (PIC X, signed zoned decimals with implied decimal points, COMP-3 packed fields, OCCURS arrays) into a field layout.
- Decodes the legacy EBCDIC (cp037) output byte for byte, using exact `Decimal` arithmetic, never floats.
- Compares it with the rows produced by the modernised job, field by field, and reports missing records, extra records and every value that differs.
- Returns a single PASS or FAIL verdict that a CI pipeline or an agent loop like HyperLoop can gate on.

## How it works

```mermaid
flowchart TD
    A[COBOL copybook .cpy] --> B[Parse fields: PIC X, zoned, COMP-3, OCCURS]
    C[Legacy job output: EBCDIC fixed-width file] --> D[Decode records with exact Decimal maths]
    B --> D
    E[Modernised job output: rows from Java / Python / cloud] --> F{Compare by record key}
    D --> F
    F -->|record missing or extra| G[Report: missing / extra keys]
    F -->|field differs| H[Report: field-level mismatch with both values]
    F -->|all equal| I[PARITY PASS]
    G --> J[PARITY FAIL: block the cut-over]
    H --> J
```

## Architecture

```mermaid
flowchart LR
    subgraph Inputs
      CPY[copybook.cpy]
      LEG[legacy .dat EBCDIC]
      NEW[new system rows]
    end
    subgraph Checker
      P[copybook.py parser and decoder]
      R[parity.py comparer]
    end
    CPY --> P
    LEG --> P
    P --> R
    NEW --> R
    R --> OUT[Parity report JSON]
    OUT --> CI[CI gate or agent feedback loop]
```

## Run it

Needs Python 3.10 or newer. No other packages are needed except `pytest` for the tests.

```bash
python3 demo.py          # runs the end-to-end demo on the sample data
python3 -m pytest -q     # runs the tests (5 passed)
```

## Demo output

```text
Copybook: 7 fields, record length 61 bytes
Legacy records: 3, modern records: 3
  MISMATCH A0000002 CUST-NAME: legacy=JOHN EXAMPLE modern=JOHN EXAMPL
  MISMATCH A0000003 BALANCE: legacy=990000.01 modern=990000.0
PARITY: FAIL
```

## What's in the repo

| File | What it does |
|---|---|
| `copybook.py` | Copybook parser, EBCDIC / zoned / COMP-3 decoders and encoders |
| `parity.py` | Field-level comparison of legacy vs modern output |
| `data/ACCTREC.cpy` | Made-up account record copybook |
| `demo.py` | Builds a mock legacy file, injects two typical rewrite bugs, and catches them |
| `tests/` | Tests for parsing, packed-decimal bytes, signed round trips and parity |

## What I inferred, and the limits

I inferred the problem from Hypercubic's public description of HyperLoop as modernisation with continuous verification. I don't know how your verification works today, so this shows one concrete approach: byte-exact decoding plus field-level diffs. It does not yet cover REDEFINES, COMP / COMP-5 binary fields, variable-length (OCCURS DEPENDING ON) records or Db2 unload formats, which would be the next steps.

This is a starting point, sized to show the approach in an afternoon's read, not a finished product. In a real engagement I would build it against your actual stack, data and edge cases.

## Work with me

I'm Soham Umap, founder of [Narrator Systems](https://narrator.systems). I build practical AI agents and automation, and I'd be glad to take this further with your team, whether that means hardening this idea, building something adjacent, or a written review of where your product could improve.

- Website: [narrator.systems](https://narrator.systems)
- GitHub: [@Sohamumap](https://github.com/Sohamumap)
