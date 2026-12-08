# IS373 Individual Record: Dylan Hrusko

This is my individual record for IS373. It has two separate deliverables:

1. **[Individual portfolio + career research](docs/1-portfolio-career.md)**
2. **[Individual RAG app + technical research](docs/2-rag-technical.md)**, code in [`rag-glass-box/`](rag-glass-box/)

The group content system (Deliverable 3) lives in the shared team record, not here.

**Stage:** Plan (review due Nov 17, 2026). The RAG app is **hosted** at https://rag.trifffling.com (observed Dec 1, 2026), deployed by GitHub Actions → Docker Hub → my DigitalOcean droplet behind Traefik. The portfolio site isn't built yet.

## Research-review index

Status labels: **planned** (not run yet), **observed locally** (I ran it on my laptop; date given), **observed in CI**, **observed hosted**. Anticipated answers and diagrams are marked as planned. They are not results.

### 1. Portfolio + career research

| Item | Where | Status |
|---|---|---|
| Four original employer postings (with access dates; P4 currently open) | [Posting records](docs/1-portfolio-career.md#posting-records) | observed (read Oct 13 and Oct 29, 2026; rechecked Nov 17, 2026; P4 read Dec 1, 2026) |
| FDE reference role | [FDE reference](docs/1-portfolio-career.md#fde-reference-role) | observed (Palantir FDSE posting, read Dec 1, 2026) |
| Two career directions compared | [Comparison](docs/1-portfolio-career.md#two-directions-compared) | done (desk research) |
| Chosen target role and reader | [Target](docs/1-portfolio-career.md#provisional-target-and-reader) | decided (provisional) |
| Responsibility-to-evidence map | [Map](docs/1-portfolio-career.md#responsibility-to-evidence-map) | done |
| Portfolio site (outline → built) | [Portfolio](docs/1-portfolio-career.md#portfolio-page-outline) | **observed hosted** Dec 8, 2026: [trifffling.com](https://trifffling.com); keyboard and phone checks recorded |
| Two layouts compared and one chosen | [Layouts](docs/1-portfolio-career.md#two-layouts-compared) | decided |
| Peer check: do reader and evidence follow from the postings? | [Peer check](docs/1-portfolio-career.md#peer-check) | partly done: Alex Wiemer reviewed (Dec 1, 2026); specific answers pending |

### 2. RAG app + technical research

| Item | Where | Status |
|---|---|---|
| Research question and intended user | [Question](docs/2-rag-technical.md#research-question-and-user) | decided |
| Original technical sources and dates checked | [Sources](docs/2-rag-technical.md#technical-sources) | done (Gemini docs re-read Dec 1, 2026) |
| Vector vs. graph comparison and choice | [Vector vs. graph](docs/2-rag-technical.md#vector-vs-graph-and-the-keyword-baseline) | decided: both, plus a BM25 baseline |
| Chosen architecture | [Architecture](docs/2-rag-technical.md#architecture) | built; **hosted** at [rag.trifffling.com](https://rag.trifffling.com) (Dec 1, 2026) |
| Permitted-source manifest | [Manifest](docs/2-rag-technical.md#permitted-source-manifest) | done |
| Sample representation (chunk + graph facts) | [Representation](docs/2-rag-technical.md#sample-representation-one-source-traced) | **observed locally**: live trace, Dec 1, 2026 |
| Evaluation questions + live results | [Evaluation](docs/2-rag-technical.md#live-evaluation-results-dec-1-2026) | **observed locally**: 44/48 across 4 modes, Dec 1, 2026 |
| Unit tests | [Checks](docs/2-rag-technical.md#checks-actually-run-vs-planned) | **observed locally**: 20/20 pass, Nov 17 and Dec 1, 2026 |
| Re-import (no duplicates) | [Checks](docs/2-rag-technical.md#checks-actually-run-vs-planned) | **observed locally**, Dec 1, 2026 |
| Partner walkthrough | [Checks](docs/2-rag-technical.md#checks-actually-run-vs-planned) | partly done: Alex Wiemer checked it works the same as his (Dec 1, 2026); traced walkthrough pending |
| Stories and checks for Build | [Stories](docs/2-rag-technical.md#observable-stories-and-checks-for-build) | 4 of 5 checks passed locally Dec 1, 2026; app hosted; citation-click UI check planned |
| Hosting, cost and resource limits | [Hosting](docs/2-rag-technical.md#hosting-and-resource-constraints) | **observed hosted** Dec 1, 2026: [rag.trifffling.com](https://rag.trifffling.com) (commit `5d511c1`) |
| **Rebuild: Ship Log** (K8s/Docker/Traefik docs assistant) | [Plan and results](docs/2-rag-technical.md#progress-and-results-dec-8-2026) | phases 0–6 done Dec 8, 2026: **observed locally** vector 15/15, hybrid 14/15, keyword 10/15, graph 6/15; **observed hosted** at [rag.trifffling.com](https://rag.trifffling.com) (restart, supported/partial/unanswerable, citations, re-import, permissions) |
| Next check | [Next](docs/2-rag-technical.md#changed--checked--next) | planned |

### Decision trail and AI use

Each section follows the same chain: **source → what I observed → my assumption or interpretation → alternatives → decision → next check.**

- **AI help:** I used Claude (an AI assistant) to find posting text I had saved in earlier chats, to draft these record pages, and to help write the RAG app code. I checked the posting details against the original postings I saved. I ran the test suite myself. On Dec 1, 2026, Claude also wrote the Docker/CI/CD setup and drove the droplet deploy through my terminal; I typed the sudo password and the Gemini key myself. Also on Dec 1, 2026, Claude ran the live evaluation, trace and re-import check on my laptop with my Gemini key, using a script against the app's own pipeline. The raw output is saved in `rag-glass-box/evidence/2026-12-01/` so I can check every number in the record against it. Claims that I have not yet verified are labeled **planned** or **assumption**.
- **Still uncertain:** whether I should target app development or data/retrieval engineering (see section 1), and whether a free-tier Gemini key can handle a hosted demo (see section 2).
- **Private material:** cover letters, application status and personal career reflection stay out of this public repo. They go in Canvas.
