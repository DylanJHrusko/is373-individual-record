# IS373 Individual Record: Dylan Hrusko

This is my individual record for IS373. It has two separate deliverables:

1. **[Individual portfolio + career research](docs/1-portfolio-career.md)**
2. **[Individual RAG app + technical research](docs/2-rag-technical.md)**, code in [`rag-glass-box/`](rag-glass-box/)

The group content system (Deliverable 3) lives in the shared team record, not here.

**Stage:** Plan (review due Nov 17, 2026). Neither deliverable is hosted yet. Hosting is planned for Build (Nov 24).

## Research-review index

Status labels: **planned** (not run yet), **observed locally** (I ran it on my laptop; date given), **observed in CI**, **observed hosted**. Anticipated answers and diagrams are marked as planned. They are not results.

### 1. Portfolio + career research

| Item | Where | Status |
|---|---|---|
| Three original employer postings (with access dates) | [Posting records](docs/1-portfolio-career.md#posting-records) | observed (read Oct 13 and Oct 29, 2026; rechecked Nov 17, 2026) |
| FDE reference role | [FDE reference](docs/1-portfolio-career.md#fde-reference-role) | planned |
| Two career directions compared | [Comparison](docs/1-portfolio-career.md#two-directions-compared) | done (desk research) |
| Chosen target role and reader | [Target](docs/1-portfolio-career.md#provisional-target-and-reader) | decided (provisional) |
| Responsibility-to-evidence map | [Map](docs/1-portfolio-career.md#responsibility-to-evidence-map) | done |
| Portfolio page outline | [Outline](docs/1-portfolio-career.md#portfolio-page-outline) | planned |
| Two layouts compared and one chosen | [Layouts](docs/1-portfolio-career.md#two-layouts-compared) | decided |
| Peer check: do reader and evidence follow from the postings? | [Peer check](docs/1-portfolio-career.md#peer-check) | planned |

### 2. RAG app + technical research

| Item | Where | Status |
|---|---|---|
| Research question and intended user | [Question](docs/2-rag-technical.md#research-question-and-user) | decided |
| Original technical sources and dates checked | [Sources](docs/2-rag-technical.md#technical-sources) | done |
| Vector vs. graph comparison and choice | [Vector vs. graph](docs/2-rag-technical.md#vector-vs-graph-and-the-keyword-baseline) | decided: both, plus a BM25 baseline |
| Chosen architecture | [Architecture](docs/2-rag-technical.md#architecture) | built locally; hosting planned |
| Permitted-source manifest | [Manifest](docs/2-rag-technical.md#permitted-source-manifest) | done |
| Sample representation (chunk + graph facts) | [Representation](docs/2-rag-technical.md#sample-representation-one-source-traced) | traced from source; live trace planned |
| Evaluation questions | [Evaluation](docs/2-rag-technical.md#evaluation-questions) | written; full live run planned |
| Unit tests | [Checks](docs/2-rag-technical.md#checks-actually-run-vs-planned) | **observed locally**: 20/20 pass, Nov 17, 2026 |
| Stories and checks for Build | [Stories](docs/2-rag-technical.md#observable-stories-and-checks-for-build) | planned |
| Hosting, cost and resource limits | [Hosting](docs/2-rag-technical.md#hosting-and-resource-constraints) | planned |
| Next check | [Next](docs/2-rag-technical.md#changed--checked--next) | planned |

### Decision trail and AI use

Each section follows the same chain: **source → what I observed → my assumption or interpretation → alternatives → decision → next check.**

- **AI help:** I used Claude (an AI assistant) to find posting text I had saved in earlier chats, to draft these record pages, and to help write the RAG app code. I checked the posting details against the original postings I saved. I ran the test suite myself. Claims that I have not yet verified are labeled **planned** or **assumption**.
- **Still uncertain:** whether I should target app development or data/retrieval engineering (see section 1), and whether a free-tier Gemini key can handle a hosted demo (see section 2).
- **Private material:** cover letters, application status and personal career reflection stay out of this public repo. They go in Canvas.
