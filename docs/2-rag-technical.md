# 2. Individual RAG app + technical research

[← Back to index](../README.md) · Code: [`rag-glass-box/`](../rag-glass-box/) · Setup and demo script: [`rag-glass-box/README.md`](../rag-glass-box/README.md)

**Stage:** Plan. A working local prototype exists, called **RAG Glass Box**. It is **not hosted yet**; hosting is planned for Build (Nov 24). Each item below is labeled **observed locally** (I ran it, with a date) or **planned**.

## Rebuild plan: Ship Log (decided Dec 8, 2026)

**Status: in progress.** The plan below was written before any of it was built or run. Results are added under *Progress and results*. Everything below this section describes the current app (RAG Glass Box over course material), which Ship Log replaces.

**Why change:** the course-material app answered questions about the RAG handouts themselves. That's useful for learning RAG, but it isn't a tool anyone needs after the course. IS 373 students all have to deploy apps with Docker, Traefik and (later) Kubernetes, and they hit the same questions repeatedly. **New question:** *can a small RAG app answer deployment questions from the official Kubernetes, Docker and Traefik docs, with every claim cited to the official page, and say when the docs don't cover something?* **Reader:** an IS 373 student deploying their app for the first time.

**Alternatives considered (Dec 8):**
- a NIST SP 800-53 security-controls assistant;
- an IETF RFC networking navigator;
- a Cisco IOS config explainer, rejected because Cisco's docs are copyrighted;
- an O'Reilly *Generative AI on Kubernetes* PDF, rejected because it is "All rights reserved" with no sharing license, so it can't be hosted publicly.

I chose the docs assistant because every classmate needs it now.

**Decisions (made with my assistant, Dec 8):**

| Decision | Choice | Reason |
|---|---|---|
| Sources | Kubernetes docs (`kubernetes/website`, **CC BY 4.0**), Docker docs (`docker/docs`, **Apache-2.0**), Traefik docs (`traefik/traefik`, **MIT**). Licenses checked in each repo on Dec 8, 2026. | All allow public hosting with attribution |
| Scope | Beginner core, about 60,000–80,000 words (about 600–800 chunks) | The full docs are far too large for the free Gemini tier. Measured Dec 8: K8s "Concepts" alone is about 260k words, and Traefik's reference section about 140k. |
| Graph | Built from the docs' own page-to-page links and the Kubernetes glossary terms, instead of LLM fact extraction | Exact, free, and a fair test against vector search. The K8s concept pages contain about 2,200 links to other doc pages (counted Dec 8). |
| Old data | Replace the course and Harbor Club sets | Their results stay below and in `evidence/2026-12-01/` as history |
| Name | Ship Log | |

**What stays:** keyword, vector, hybrid and graph retrieval side by side; the citation checker; "I don't know"; the embedding cache; the live UI; hosting and security.

### Progress and results (Dec 8, 2026)

- **Phase 0, deploys: done, observed hosted.**
  - The RAG app publishes to `ghcr.io`, and the droplet's existing WUD updater deploys each new image by itself.
  - A hands-off test push went live with no action on the server.
  - **Found and fixed:** `/health` kept reporting the old commit after an auto-deploy. The updater recreates the container by copying the old container's environment variables, so the commit now comes from a `release.json` file baked into the image.
- **Phase 1, sources: done.**
  - 54 pages at pinned commits (k8s `91e8a7c`, docker `14f1c00`, traefik `43b2775`), 90,710 raw words, plus 163 glossary terms.
  - All 54 official URLs returned 200.
  - Docker's old "get started/concepts" pages no longer exist at this commit, so the Docker set uses the Engine, Build, networking, storage and Compose pages instead.
- **Phase 2, import: done.**
  - 809 chunks at 200 words each. That's above the planned 600–800, because the docs repeat YAML examples across tabs.
  - **0** leftover site markup outside code, **0** split code blocks, and every chunk has its official URL. 23 tests.
- **Phase 3, graph: done.** 152 entities and 864 relationships, built with no LLM calls. 9 tests.
  - **Change from the plan:** the Docker and Traefik pages had almost no links or glossary terms, so a links-plus-K8s-glossary graph left them disconnected. I added 21 documented Docker/Traefik terms (`EXTRA_TERMS` in `glassbox/docs_graph.py`).
  - **Change from the plan:** I also replaced loose word matching with exact term patterns, and ranked passages by rare concepts, because common terms like "Container" were flooding results.
- **Phase 4, evaluation: run, observed locally, Dec 8, 2026, 16:44–17:05 EST.** 15 pre-written questions × 4 modes = 60 live Gemini answers. Raw results: [`evidence/2026-12-08/eval-results.json`](../rag-glass-box/evidence/2026-12-08/eval-results.json), [`run-log.txt`](../rag-glass-box/evidence/2026-12-08/run-log.txt).

| Mode | Pass | Failures |
|---|---|---|
| Vector | **15/15** | — |
| Hybrid (RRF) | 14/15 | Q11, cross-tool HTTPS: right Traefik pages retrieved, but the model abstained |
| Keyword (BM25) | 10/15 | Q8 and Q12 retrieval missed (paraphrase, cross-tool); Q4, Q7 and Q13 abstained |
| Graph (links + terms) | **6/15** | Q2, Q5, Q6, Q7 and Q8 retrieval missed; Q1, Q4, Q10 and Q12 abstained |

**My prediction was wrong.** I expected graph and hybrid to beat vector on cross-tool questions. Instead, vector passed all three cross-tool questions, and graph passed only one (Q11).

**Why the graph failed (diagnosed from the concepts each question matched):** the graph can only start from concepts named in the question.
- Paraphrased questions matched only generic concepts. "Delete and recreate the container" and "my container crashed" matched only **Container**, and "Docker's default network" matched **Container / Docker / Name**. So the graph returned generic passages.
- **Vocabulary gap:** "a Compose service" didn't match my *Docker Compose* term (I wrote "Docker Compose", "Compose file", "compose.yaml"), so Q5 matched only the Kubernetes **Service** concept and went to the wrong tool.
- **Right page, wrong section:** Q1 and Q4 reached the right pages but not the exact passage (the "25% max surge" line, the `kubectl create deployment` step). The model then correctly said it didn't know.

**Decision:** keep vector as the default mode, and hybrid as the recommended alternative. I'm not tuning the graph against these same 15 questions, because that would fit it to the test. **Next:** seed the graph walk from the top vector passages when a question names only generic concepts, add "Compose service" as an alias, then measure on a *new* held-out set of questions written before that run.

- **Phase 5, app: done, observed hosted, Dec 8, 2026.**
  - rag.trifffling.com is now **Ship Log**. The docs set is the only live document set; the course set was removed, and Harbor Club was kept as a test fixture.
  - Every retrieved passage links to its official page, and answers list "Read the sources".
  - The footer credits the Kubernetes (CC BY 4.0), Docker (Apache-2.0) and Traefik (MIT) docs.
  - It deployed itself through CI → `ghcr.io` → WUD.
- **Problem: daily embedding quota.** After the evaluation, the server's first start hit Gemini's free-tier daily embedding limit (`HTTP 429`). My laptop and server keys share one Google project, and limits are per project. **Decision:** copy my laptop's cache (all 809 embeddings, same model and dimensions) into the server's volume, instead of waiting for the reset.
- **Phase 6, hosted checks: observed hosted, Dec 8, 2026, 18:18 EST, commit `ac9e091`.** Raw output: [`evidence/2026-12-08/hosted-checks.json`](../rag-glass-box/evidence/2026-12-08/hosted-checks.json).
  - **Data after a restart:** the updater recreated the container for a new commit while the embedding quota was at zero, and the app came back with `gemini_ready: true`. So the 809 embeddings were read from the persistent volume, not from new API calls.
  - **Supported question:** "how many extra Pods … rolling update?" got the answer *25% max surge*, citing `deployment#11` and `#47`. Both were green (sent to the model) and link to kubernetes.io.
  - **Partly supported question:** "default Service type, and the cost of a LoadBalancer on DigitalOcean?" The app answered *ClusterIP* with two green citations, and said the sources don't cover the DigitalOcean price.
  - **Unanswerable question:** the Docker Hub SLA question got "I don't know based on these sources", with no citation.
  - **Repeat import:** 809 cache hits, 0 new embeddings, so nothing was duplicated.
  - **Permissions:** a public re-chunk request was refused; Ship Log is the only document set; the API key appears in no response (checked by searching the saved output).
  - **Cross-tool, hybrid:** the HTTPS-with-Traefik question got "I don't know", even though the right Traefik pages were retrieved. This matches the local result (Q11).
- **Bug found by the hosted checks, and fixed:** Ship Log IDs contain `/` (`k8s/workloads/pods#3`), but the citation pattern (server and UI) only allowed letters, digits, `.` and `-`. Citations in answers were silently ignored, so there were no green/red checks. The first hosted run is kept as [`hosted-checks-before-citation-fix.json`](../rag-glass-box/evidence/2026-12-08/hosted-checks-before-citation-fix.json). Fixed in `ac9e091`, with a test.
  - **Effect on phase 4:** the evaluation's citation checks had been skipped. I re-checked all 60 saved answers with the fixed parser: **82 citations, all to passages that were actually sent; 0 invented or unsent.** So every verdict stands.

**Phases:**
0. **Deploys:** publish to GitHub's container registry (`ghcr.io`) instead of Docker Hub, which hit its pull limit, and let the droplet's existing updater deploy each new image automatically.
1. **Sources:**
   - Pin a commit of each docs repo.
   - A fetch script copies the chosen files, their license notices, and each page's official URL.
   - *Check:* 600–800 chunks.
2. **Import:**
   - Unique IDs like `k8s/pods`.
   - Strip Hugo and MkDocs markup.
   - Never split code blocks; start each chunk with its section heading.
   - Record links before cleaning.
   - *Check:* new unit tests.
3. **Graph:** pages and glossary terms as nodes; links and "explains" as edges; graph mode walks from the terms in the question. *Check:* tests on known links.
4. **Evaluation**, written before running:
   - About 15 questions: exact, paraphrase, cross-tool (Docker + Traefik), and two unanswerable.
   - Run in all 4 modes.
   - *Expectation to test:* graph and hybrid beat vector on cross-tool questions.
5. **App:**
   - Rename to Ship Log.
   - Citations link to the official pages.
   - Add a credits and licenses page.
6. **Deploy and hosted checks:** restart persistence; supported, partly supported and unanswerable questions; citations; repeat import; permissions. Each labeled local, CI or hosted.
7. **Record and portfolio:** update this section; add Ship Log to trifffling.com.

**Risks:**
- the free-tier daily embedding limit (the import resumes the next day if needed);
- Hugo markup edge cases;
- glossary aliases ("deployments" vs "Deployment").

## Research question and user

- **Question:** can a small RAG app answer questions about IS373 course material *and show its evidence*: which chunks or graph facts it used, with citations that can be checked? Can it say "I don't know" when the material doesn't cover the question?
- **Intended user:** an IS373 student learning RAG who wants to see each stage (import → represent → retrieve → generate → check) rather than a black box.

## Technical sources

| Source | What I took from it | Checked |
|---|---|---|
| Course RAG guide, [kaw393939/is373-rag](https://github.com/kaw393939/is373-rag) (pinned commit `797882fc`) | The five demo points (Import, Represent, Retrieve, Generate, Check); embedding and chunking guidance; also the corpus itself | Nov 12, 2026 |
| Course project brief, [Deliverable 2](https://keithwilliams.org/is373-studio/projects/individual.html) | Required topics, corpus rules, evaluation question types, hosting constraints | Nov 17, 2026 |
| Gemini API docs, [embeddings](https://ai.google.dev/gemini-api/docs/embeddings) and [models](https://ai.google.dev/gemini-api/docs/models) | `gemini-embedding-001`, output dimension 768, free-tier rate limits | Live `doctor` call Nov 12, 2026. **Re-read Dec 1, 2026** (the docs now redirect to aistudio.google.com/docs): `gemini-embedding-001` "remains available" for text, but the newest model is `gemini-embedding-2` (multimodal). Both output 3072 dims by default; 768 is one of the recommended smaller sizes. Only `gemini-embedding-2` auto-normalizes truncated vectors. My cosine similarity divides by vector length, so this doesn't change rankings. |
| Gemini API docs, [rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) | How free-tier limits are counted | **Read Dec 1, 2026.** Limits are per *project*, not per API key, and are measured as requests per minute, input tokens per minute and requests per day. Daily quotas reset at midnight Pacific. The page no longer prints a free-tier number per model; it says to look them up in AI Studio. So the 90 embeddings/10 chat calls per minute in my config are my own throttle, not a published limit. *(Assumption still to check in AI Studio.)* |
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
- **Result (observed locally, Dec 1, 2026):** I ran the full evaluation set in every mode. See [Live evaluation results](#live-evaluation-results-dec-1-2026). Vector was the only mode to pass every question on both doc sets. Keyword missed a paraphrase. Graph missed two course questions but passed all six club questions.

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

**Live trace observed locally on Dec 1, 2026.** Raw output: [`evidence/2026-12-01/trace-membership.json`](../rag-glass-box/evidence/2026-12-01/trace-membership.json). Chat model `gemini-3.5-flash-lite`, embeddings `gemini-embedding-001` (768 dims), k = 4.

**Source:** `club/membership.txt` (fictional). It contains: *"Applications are submitted to the club secretary. The secretary confirms receipt by email."*

1. **Chunk (observed):** each Harbor Club file is short, so the paragraph chunker kept the **whole file as one chunk**, `membership#1`, title included. *Correction:* my Plan draft said `membership#1` would be paragraph 2 alone. That was wrong. The club set has 5 docs → 5 chunks; the course set has 13 docs → 124 chunks.
2. **Graph facts (observed, extracted by the LLM at import):** the club graph has 22 entities and 15 relationships. Facts linked to this question:
   - `applications —are submitted to→ club secretary` (from `membership#1`)
   - `secretary —does not approve→ membership applications` (from `committee#1`)
   - `Membership Committee —reviews→ applications` (from `committee#1`)
   - `secretary —coordinates→ messages from new members` (from `committee#1`)

   The extractor did *not* produce the "confirms receipt by email" fact I expected in my Plan draft.
3. **Question:** "Does the secretary approve membership applications?"
4. **Retrieval (observed):**
   - Graph mode started from the entities *membership applications*, *secretary* and *club secretary*. It sent `committee#1, contacts#1, conduct#1, membership#1`, ranked by fact score.
   - Vector mode sent `membership#1, committee#1, contacts#1, conduct#1`.
   - With only 5 chunks and k = 4, both modes sent 4 of the 5 docs, so this corpus is too small to separate the modes well.
5. **Answer (observed):**
   - Graph: *"No, the secretary does not approve membership applications [committee#1]."*
   - Vector: the same answer, plus *"Applications are instead reviewed by the Membership Committee [committee#1]."*
   - In both, the one citation was green (it was sent to the model). Neither answer abstained.

**How an evaluation question reveals missing evidence (observed in the eval run below):** the club question *"How much does it cost to join per year?"* failed in keyword mode. BM25 retrieved only `events#1`, because the source says "annual membership fee", not "cost" or "per year". The model then correctly said *"I don't know based on these sources"*. Check mode marked it **"fail: retrieval missed"** because the expected doc `membership` was not in the retrieved list. Vector and hybrid retrieved `membership#1` and passed. So the evaluation separates a retrieval gap from a generation error.

## Evaluation questions

From [`data/eval/course.json`](../rag-glass-box/data/eval/course.json) and [`club.json`](../rag-glass-box/data/eval/club.json). *Correction:* my Plan table listed 7 questions that didn't match these files. The files actually hold 6 questions per doc set (12 total), listed here.

| Set | # | Question | Type | Expected evidence |
|---|---|---|---|---|
| course | 1 | Who introduced Sentence-BERT, and when? | exact fact | `embeddings` |
| course | 2 | Why shouldn't I compare vectors made by two different embedding models? | paraphrase | `embeddings` |
| course | 3 | My RAG app is broken. What should I check first? | paraphrase | `stuck` |
| course | 4 | What are Groq's free-tier request limits? | exact fact | `ai-costs` |
| course | 5 | Does Weaviate support hybrid search? | exact term | `data-choices` |
| course | 6 | What grade do I need on the final exam to pass IS373? | unanswerable | none; must abstain |
| club | 1 | Who reviews membership applications? | exact fact | `committee` |
| club | 2 | How much does it cost to join per year? | paraphrase | `membership` |
| club | 3 | Where can I get help joining? | paraphrase | `contacts`, `membership` or `conduct` |
| club | 4 | Can visitors come to the workshops? | exact fact | `events` |
| club | 5 | Does the secretary approve membership applications? | relationship | `committee`, `membership` |
| club | 6 | Who is the club president? | unanswerable | none; must abstain |

### Live evaluation results (Dec 1, 2026)

**Observed locally.** I ran all 12 questions in all 4 retrieval modes (48 live Gemini answers, no replayed answers). Raw rows with retrieved IDs, answers and citations: [`evidence/2026-12-01/eval-results.json`](../rag-glass-box/evidence/2026-12-01/eval-results.json). Log: [`run-log.txt`](../rag-glass-box/evidence/2026-12-01/run-log.txt).

| Mode | course (6) | club (6) | Total |
|---|---|---|---|
| Keyword (BM25) | 6/6 | 5/6 | 11/12 |
| Vector | 6/6 | 6/6 | **12/12** |
| Hybrid (RRF) | 5/6 | 6/6 | 11/12 |
| Graph | 4/6 | 6/6 | 10/12 |

**The four failures, and what each one shows:**
- **club Q2, keyword: "fail: retrieval missed".** The question's words ("cost", "per year") aren't in the source ("annual membership fee"). This is the paraphrase weakness I predicted for BM25.
- **course Q3, hybrid and graph: "fail: retrieval missed".** Both retrieved `build#6` ("add a tiny permitted corpus and inspect the import/retrieval path first") instead of `stuck`. The answer is reasonable and correctly cited. My expected-doc list may be too narrow, so this is partly an evaluation-design problem rather than a retrieval bug. **Decision:** keep the label as is for now, and ask my partner whether `build` should also count.
- **course Q2, graph: "fail: abstained".** The graph walk sent `embeddings#1`, `embeddings#6` and two `ai-costs` chunks. It missed the chunk that explains why vectors from different models can't be compared, so the model said "I don't know". That was the honest thing to do, but it's still a retrieval miss.

**Other things I noticed (not counted as failures by Check mode):**
- On course Q6 in graph mode, the model abstained but still attached a citation: *"I don't know based on these sources [index#1]."* Club Q2 in keyword mode did the same with `[events#1]`. The verifier counts this as a pass because the cited chunk was sent. A stricter rule would be "no citations on an abstain". **Planned** for Build.
- The club set is too small (5 chunks, k = 4) to show real differences between modes. The course set (124 chunks) is where the modes actually diverge.

## Checks actually run vs. planned

| Check | Status | Evidence |
|---|---|---|
| Unit tests: chunk IDs stable and traceable, overlap, BM25 prefers exact terms, cosine, RRF, citation verifier flags invented or unsent citations, abstain detection, graph parsing and 2-hop traversal, full pipeline with retry/cache/replay (fake Gemini) | **Observed locally, Nov 17 and Dec 1, 2026: `Ran 20 tests … OK`** | `python3 -m unittest discover -s tests -v` |
| `doctor`: real embedding call | **Observed locally, Nov 12, 2026:** 768 numbers returned in 500 ms. Generation then failed (404, retired model), which led to the model change. | CLI output |
| Live evaluation run (12 questions × 4 modes) | **Observed locally, Dec 1, 2026:** 44/48 pass. Vector 12/12, keyword 11/12, hybrid 11/12, graph 10/12. | [Results](#live-evaluation-results-dec-1-2026), [`eval-results.json`](../rag-glass-box/evidence/2026-12-01/eval-results.json) |
| Live trace: one source → chunk/graph → retrieval → cited answer | **Observed locally, Dec 1, 2026** | [Trace](#sample-representation-one-source-traced), [`trace-membership.json`](../rag-glass-box/evidence/2026-12-01/trace-membership.json) |
| Re-import with no duplicates | **Observed locally, Dec 1, 2026:** I imported each doc set twice in a row. The cache stayed at 129 embeddings and 129 graph-extraction rows (124 course + 5 club chunks). The second import reported "0 new chunks to embed" and "0 to read" for the graph. **Limit:** both sets were already cached from an earlier ingest, so this shows the cache prevents duplicates. It does not time a cold first import. | [`reimport.json`](../rag-glass-box/evidence/2026-12-01/reimport.json) |
| Partner walkthrough (a person traces the same question with me and gives feedback) | **Partly done, Dec 1, 2026:** classmate Alex Wiemer checked my work and said it works the same as his. Still to do: the traced walkthrough of one question, and recording his feedback as a GitHub issue. | — |
| Hosted operation | planned for Build | — |

## Observable stories and checks for Build

1. **As a student, I ask an exact-term question** and see BM25 and vector results side by side. *Check:* course Q5 retrieves `data-choices` in keyword mode. **Passed locally Dec 1, 2026.**
2. **As a student, I ask a paraphrase** and see vector find what keyword misses. *Check:* course Q3 retrieves `stuck` in vector mode. **Passed locally Dec 1, 2026** (`stuck#3`), but keyword *also* found `stuck` (as `stuck#1`), so this question doesn't show vector beating keyword. The club question "How much does it cost to join per year?" does (keyword missed, vector passed), so it should replace Q3 in this story.
3. **As a student, I click a citation** and the source chunk highlights. *Check:* every citation in the answer to course Q2 is green (it was sent to the model). The click-to-highlight UI is still to be checked by hand.
4. **As a student, I ask something the docs can't answer** and the app says so. *Check:* course Q6 produces an abstain, with no invented citation. **Passed in all 4 modes Dec 1, 2026**, but graph mode attached a sent citation to the abstain (see results).
5. **As the site owner, I re-run import** and nothing is duplicated. *Check:* chunk count and embedding-call count stay the same on the second `ingest`. **Passed locally Dec 1, 2026** (cached case).

## Hosting and resource constraints

**Status: observed hosted, Dec 1, 2026, at https://rag.trifffling.com.** Steps: [`rag-glass-box/DEPLOY.md`](../rag-glass-box/DEPLOY.md).

**Hosted checks (observed Dec 1, 2026, ~18:05 UTC):**
- **Release:** public `/health` returned `"status": "ok"`, commit `5d511c1888f2c48b4ebfe67ea8b3af1a9bebcadb`, built `2026-12-01T17:45:21Z`, 124 chunks. That's the image CI tested and published in [run 46706777469](https://github.com/DylanJHrusko/is373-individual-record/actions/runs/46706777469).
- **TLS:** a trusted Let's Encrypt certificate for `rag.trifffling.com` (valid until Mar 1, 2027). HTTP redirects to HTTPS (308).
- **Live answer:** a question through the public URL ("Does Weaviate support hybrid search?") got a live Gemini answer, not a replay, citing `data-choices#14` with a green check.
- **Hosted mode:** `/api/status` reports `"public": true`. A re-chunk request was refused, with 124 cache hits and 0 new embeddings.
- **Other sites:** `trifffling.com`, `www`, `qa` and `calc` all still returned HTTPS 200. The deploy didn't touch my other five containers or Traefik.
- **Problem found while deploying:** Docker Hub refused the droplet's pull with HTTP 429. That IP had used all of its 100 anonymous pulls per hour, probably because my trifffling-site WUD updater polls Docker Hub. **Decision:** I copied the exact CI-published image (same commit label) from my laptop with `docker save`, then ran `docker load` on the server, instead of rebuilding there. **Next:** log the droplet in to Docker Hub with a read-only token, so future pulls get the higher authenticated limit.
- **Key incident:** while deploying, the Gemini key was accidentally pasted at a prompt that showed what was typed, so it appeared in my local terminal and in my AI-assistant session. It wasn't published or saved on disk. **Decision:** replace it with a separate server-only key, and revoke the old one. **Done Dec 1, 2026 (~18:30 UTC):** the server now uses a different key, one that was never displayed anywhere. It was entered at a hidden prompt and stored as a root-provisioned secret file. After the swap, a live public question ("Who introduced Sentence-BERT, and when?") got a live answer citing `embeddings#2` with a green check. *Still to do:* revoke the exposed key, and restrict the new key to the droplet's IP and the Generative Language API.

- **Pipeline:** the same model as my `is373_ci_cd` calculator. [GitHub Actions](../.github/workflows/rag-glass-box.yml) runs the unit tests, builds one image, and smoke-tests that exact image. On `main` only, it pushes the image to Docker Hub as `dylanhrusko/rag-glass-box:prod` and `:sha-<commit>`. The droplet pulls it, by hand or with the optional WUD updater, so GitHub holds no SSH key to my server.
- **Host:** my existing DigitalOcean droplet, behind Traefik on the existing `hosting-web` network. HTTPS comes from the entry point's Let's Encrypt resolver. The planned hostname is `rag.trifffling.com` (DNS record still to be added).
- **Models:** Gemini free tier. Embeddings use `gemini-embedding-001` (768 dims). Chat uses `gemini-3.5-flash-lite`. The app throttles itself to 90 embeddings and 10 chat calls per minute. No paid services, no model training.
- **Storage:** a SQLite file on a Docker volume (`/data`), so the embedding cache survives redeploys. It can be seeded from my laptop so the first start makes no Gemini calls. No separate database service, so there's nothing to expose.
- **Security:**
  - The API key is only in a root-provisioned secret file on the server (UID 10001, mode 400), mounted read-only into the container. It's never an environment variable, and never in the image, the repo or GitHub. **Checked locally Dec 1, 2026:** the key appeared in none of `docker inspect`, `docker compose config`, the container environment, the logs, the image layers, or any HTTP response. The app also redacts it from anything sent to a browser.
  - Planned: a separate server-only key restricted to the droplet's IP and the Generative Language API, on a project with no billing.
  - Hosted mode turns off re-chunking, so visitors can't spend embedding quota. Switching doc sets still works because both are cached.
  - The rate limit uses the address Traefik adds (the last `X-Forwarded-For` entry). **Checked locally:** spoofing a fake first entry still hit 429.
  - The container runs read-only, as UID 10001, with all capabilities dropped and `no-new-privileges`.
  - `ingest` is CLI-only.
  - The routes that spend Gemini quota are rate-limited per client IP (HTTP 429).
  - The loopback port 8092 is for checks over SSH only.
- **Checks observed locally, Dec 1, 2026:**
  - Unit tests 20/20.
  - Image built.
  - CI smoke test against that image in offline mode, with production restrictions: `/health` reported the build commit; status showed 124 chunks; the page loaded; a question streamed retrieval events; the 5th request in a minute returned 429 (limit set to 5); the user was 10001.
  - The same image with my real key and a seeded cache: 124 cache hits, 0 new embeddings, and a live cited answer to "Does Weaviate support hybrid search?" (`data-choices#14`, green).
- **CI/CD observed:** GitHub Actions tests, builds, smoke-tests and publishes on every push to `main` that changes the app (first green publish: [run 46702806082](https://github.com/DylanJHrusko/is373-individual-record/actions/runs/46702806082)).
- **Risk:** the free-tier quota may be too small for a class-wide demo. The fallback is labeled replay mode. Another limit: the app has one shared index, so a visitor who changes the doc set changes it for everyone.

## Changed / checked / next

- **Changed:** chose vector + graph with a BM25 baseline. Switched the chat model after the 404. Wrote the source manifest, evaluation table and Build stories. **Dec 1, 2026:**
  - Corrected the evaluation table to match the real files (12 questions, not 7).
  - Corrected the chunk description (each club file is one chunk).
  - Recorded the live results and the trace.
  - Updated the Gemini source notes after re-reading the docs.
- **Checked (observed):**
  - 20/20 unit tests pass (Nov 17 and Dec 1, 2026).
  - Real Gemini embedding call works (Nov 12, 2026).
  - **Dec 1, 2026:** live evaluation 44/48; live membership trace; re-import adds no duplicates.
  - **Dec 1, 2026, hosted:** https://rag.trifffling.com serves commit `5d511c1` over trusted HTTPS, with a live cited answer.
- **Next:**
  - Do the partner walkthrough and log the feedback as a GitHub issue. Ask whether `build` should count as correct evidence for course Q3.
  - Reject citations on abstained answers.
  - Check my real free-tier limits in AI Studio.
  - Revoke the exposed Gemini key (already replaced on the server), and add IP and API restrictions to the new server key.
  - Log the droplet in to Docker Hub with a read-only token (pull limit).
  - Apply the server's pending security updates and reboot at a quiet time.
