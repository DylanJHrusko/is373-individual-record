# 2. Individual RAG app + technical research

[← Back to index](../README.md) · Code: [`rag-glass-box/`](../rag-glass-box/) · Setup and demo script: [`rag-glass-box/README.md`](../rag-glass-box/README.md)

**Stage:** Plan. A working local prototype exists, called **RAG Glass Box**. It is **not hosted yet**; hosting is planned for Build (Nov 24). Each item below is labeled **observed locally** (I ran it, with a date) or **planned**.

## Research question and user

- **Question:** can a small RAG app answer questions about IS373 course material *and show its evidence*: which chunks or graph facts it used, with citations that can be checked? Can it say "I don't know" when the material doesn't cover the question?
- **Intended user:** an IS373 student learning RAG who wants to see each stage (import → represent → retrieve → generate → check) rather than a black box.

## Technical sources

| Source | What I took from it | Checked |
|---|---|---|
| Course RAG guide, [kaw393939/is373-rag](https://github.com/kaw393939/is373-rag) (pinned commit `797882fc`) | The five demo points (Import, Represent, Retrieve, Generate, Check); embedding and chunking guidance; also the corpus itself | Nov 12, 2026 |
| Course project brief, [Deliverable 2](https://keithwilliams.org/is373-studio/projects/individual.html) | Required topics, corpus rules, evaluation question types, hosting constraints | Nov 17, 2026 |
| Gemini API docs, [embeddings](https://ai.google.dev/gemini-api/docs/embeddings) and [models](https://ai.google.dev/gemini-api/docs/models) | `gemini-embedding-001`, output dimension 768, free-tier rate limits | Confirmed by my live `doctor` call, Nov 12, 2026. I still need to re-read the docs page for the current limits. |
| BM25 (Robertson & Zaragoza, *The Probabilistic Relevance Framework*, 2009) | Keyword baseline scoring | Background reference. Re-reading it is planned. |
| Reciprocal Rank Fusion (Cormack, Clarke & Büttcher, SIGIR 2009) | How hybrid search merges the keyword and vector rankings | Background reference. Re-reading it is planned. |

Gemini also returned an observed error: on Nov 12, `gemini-2.5-flash-lite` came back with HTTP 404 ("no longer available to new users"). **Decision:** switch the default chat model to `gemini-3.5-flash-lite`, which can be changed in `.env`.

## Vector vs. graph, and the keyword baseline

| | **Keyword baseline (BM25)** | **Vector** (Gemini embeddings + cosine) | **Graph** (entities + typed relationships) |
|---|---|---|---|
| Good at | Exact terms ("Weaviate", "Groq") | Paraphrases ("my app is broken, what do I check?") | Relationship questions ("Does the secretary approve applications?") |
| Weak at | Different wording for the same idea | Exact rare terms; showing *why* two things are related | Questions with no clear entities; needs an extraction step |
| Cost | Free, local | 1 embedding call per chunk (cached) + 1 per question | 1 LLM extraction call per chunk at import |

**Decision: both vector and graph, compared against the BM25 baseline, plus a hybrid (RRF) mode.**
- **Reason:** the course corpus is prose, where vector search wins on paraphrases. The Harbor Club corpus is full of roles and rules (secretary, committee, applications), where a two-hop graph walk gives evidence a single chunk may not.
- **Each method's contribution:** vector finds passages with similar meaning. The graph finds facts linked to the entities a question names. Every graph fact keeps the ID of the chunk it came from, so graph answers still cite source passages.
- **Bounded design comparison #1:** retrieval mode (keyword vs. vector vs. hybrid vs. graph) on the same question. The app shows them side by side, with a badge where they disagree.
- **Bounded design comparison #2:** chunk boundaries (paragraph-based vs. fixed-size, with an overlap setting) in the Chunking lab.
- **Next check (planned):** run the evaluation set in each mode and record which mode retrieves the expected document for each question.

## Architecture

Python standard library only, plus the Gemini REST API. Files are in [`rag-glass-box/glassbox/`](../rag-glass-box/glassbox/).

```text
documents (.md/.txt)
  → chunking.py   clean (strip front matter and links), split by paragraph or fixed size, stable chunk IDs (doc#n)
  → gemini.py     batch embeddings (gemini-embedding-001, 768 dims)
  → store.py      SQLite: chunks + vectors + text hash (re-import only re-embeds changed text)
  → graph.py      LLM extracts (subject, relation, object) triples per chunk → knowledge graph with chunk IDs
question
  → bm25.py / vectors.py (cosine) / RRF hybrid / graph walk (1–2 hops)
  → pipeline.py   prompt containing only the retrieved chunk IDs → streamed answer
  → verify        each citation checked: was it actually sent? (green = sent, red = invented or not sent); abstain detection
app.py            web UI over Server-Sent Events (localhost:8000) + CLI: doctor / ingest / ask
```

When there is no key or no internet, the app falls back to TF-IDF vectors and replays saved answers, labeled "replayed". That mode is for interface testing only. It is not counted as a real result.

## Permitted-source manifest

| Doc set | Doc IDs | Origin | Version | Permission |
|---|---|---|---|---|
| `course` | ai-costs, build, check, chunking, data-choices, embeddings, from-app-studio, index, library-survey, plan, prompts, reference, stuck (13) | Instructor's public course guide, [kaw393939/is373-rag](https://github.com/kaw393939/is373-rag) | commit `797882fc1043e15db4f210e29cd3e97b35615294` | Public course material provided by the instructor for this assignment |
| `club` | committee, conduct, contacts, events, membership (5) | Instructor's "Harbor Club" lab fixtures | same commit | Synthetic teaching fixture ("not a real policy") |

No secrets and no student records are included. The API key lives only in `.env`, which is gitignored.

## Sample representation: one source traced

**Source:** `club/membership.txt` (fictional), paragraph 2: *"Applications are submitted to the club secretary. The secretary confirms receipt by email."*

1. **Chunk (from the code's design):** ID `membership#1`, with the doc ID, position and text hash. It is embedded as one 768-number vector.
2. **Graph facts (expected; planned to capture live):** triples such as `applications —submitted to→ club secretary` and `secretary —confirms receipt by→ email`. Each stores `membership#1` as its source. The `committee` doc supplies who actually approves.
3. **Question:** "Does the secretary approve membership applications?"
4. **Retrieval:** graph mode starts from *secretary* and *membership applications*, then walks 1–2 hops. Vector mode returns the closest chunks by cosine similarity.
5. **Answer:** must cite `membership#…` and/or `committee#…`. The verifier marks a citation green only if that chunk was in the prompt.

**How an evaluation question would reveal a problem:** if the `committee` chunk isn't retrieved, the model sees only "applications are submitted to the secretary". It may wrongly say the secretary approves. The check catches this because the expected doc list includes `committee`, and the retrieval trace shows it missing.

**Status:** steps 1–5 describe the design. **The live trace (actual returned IDs, graph path and answer text) is planned** for the partner walkthrough. I will paste it here with a date.

## Evaluation questions

From [`data/eval/course.json`](../rag-glass-box/data/eval/course.json) and [`club.json`](../rag-glass-box/data/eval/club.json):

| # | Question | Type | Expected evidence |
|---|---|---|---|
| 1 | Does Weaviate support hybrid search? | exact term | `data-choices` |
| 2 | Who introduced Sentence-BERT, and when? | exact fact | `embeddings` |
| 3 | Why shouldn't I compare vectors made by two different embedding models? | paraphrase | `embeddings` |
| 4 | My RAG app is broken. What should I check first? | paraphrase | `stuck` |
| 5 | Does the secretary approve membership applications? | relationship (club set) | `membership`, `committee` |
| 6 | What grade do I need on the final exam to pass IS373? | unanswerable | none; must abstain |
| 7 | Who is the club president? | unanswerable (club set) | none; must abstain |

**Status:** written. A full live run of all questions with recorded verdicts is **planned**; the app's Check mode does this.

## Checks actually run vs. planned

| Check | Status | Evidence |
|---|---|---|
| Unit tests: chunk IDs stable and traceable, overlap, BM25 prefers exact terms, cosine, RRF, citation verifier flags invented or unsent citations, abstain detection, graph parsing and 2-hop traversal, full pipeline with retry/cache/replay (fake Gemini) | **Observed locally, Nov 17, 2026: `Ran 20 tests … OK`** | `python3 -m unittest discover -s tests -v` |
| `doctor`: real embedding call | **Observed locally, Nov 12, 2026:** 768 numbers returned in 500 ms. Generation then failed (404, retired model), which led to the model change. | CLI output |
| Live evaluation run (all 6 questions, each mode) | planned | — |
| Re-import with no duplicates | planned (logic covered by text-hash caching; not run as a separate check) | — |
| Partner walkthrough: one source → chunk/graph → retrieval → cited answer | planned | — |
| Hosted operation | planned for Build | — |

## Observable stories and checks for Build

1. **As a student, I ask an exact-term question** and see BM25 and vector results side by side. *Check:* question 1 retrieves `data-choices` in keyword mode.
2. **As a student, I ask a paraphrase** and see vector find what keyword misses. *Check:* question 4 retrieves `stuck` in vector mode (shows an "only vector" badge).
3. **As a student, I click a citation** and the source chunk highlights. *Check:* every citation in the answer to question 3 is green (it was sent to the model).
4. **As a student, I ask something the docs can't answer** and the app says so. *Check:* question 6 produces an abstain, with no invented citation.
5. **As the site owner, I re-run import** and nothing is duplicated. *Check:* chunk count and embedding-call count stay the same on the second `ingest`.

## Hosting and resource constraints

**Status: planned.**
- **Host:** my existing DigitalOcean droplet (Ubuntu 24.04), behind Traefik, deployed through the same GitHub Actions → Docker CI as my other sites.
- **Models:** Gemini free tier. Embeddings use `gemini-embedding-001` (768 dims). Chat uses `gemini-3.5-flash-lite`. The app throttles itself to 90 embeddings and 10 chat calls per minute. No paid services, no model training.
- **Storage:** SQLite file on a Docker volume, so it persists across deploys. No separate database service, which means there is nothing to expose publicly.
- **Security:** API key only in a server-side environment variable. `ingest` and admin actions are CLI or server only, never public. Public question requests are rate-limited.
- **Risk:** the free-tier quota may be too small for a class-wide demo. The fallback is labeled replay mode, and I will document the limit.

## Changed / checked / next

- **Changed:** chose vector + graph with a BM25 baseline. Switched the chat model after the 404. Wrote the source manifest, evaluation table and Build stories.
- **Checked (observed):** 20/20 unit tests pass (Nov 17, 2026). Real Gemini embedding call works (Nov 12, 2026).
- **Next:** run the live evaluation in every mode and record the results. Do the partner walkthrough and log feedback as a GitHub issue. Containerize and deploy to the droplet for Build (Nov 24).
