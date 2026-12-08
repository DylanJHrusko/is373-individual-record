# RAG Glass Box

A local web app that shows retrieval-augmented generation (RAG) **while it happens**: every stage (embed → retrieve → prompt → generate → verify) appears on screen the moment it finishes, with timings.

Built as a companion to the IS373 RAG guide ([kaw393939/is373-rag](https://github.com/kaw393939/is373-rag)). It covers the guide's five demo points: **Import, Represent, Retrieve, Generate, Check**.

- **Python standard library only.** No `pip install`, no model downloads.
- **Gemini API (free tier)** for both embeddings and answers.
- **Works offline too.** Without a key or internet, it falls back to TF-IDF vectors and replays saved answers, clearly labeled.

## Setup (5 minutes)

1. Get a free Gemini API key at **https://aistudio.google.com/apikey**.
2. Create your `.env` and paste the key:

   ```bash
   cp .env.example .env
   ```

3. Check that the key works (one embedding plus one short answer):

   ```bash
   python3 app.py doctor
   ```

4. Pre-embed both document sets and build their knowledge graphs. Do this the night before; it's cached in `data/glassbox.sqlite`. It takes a few minutes because it waits to stay under the free-tier limits. If Google returns "high demand" errors, it retries; if it still stops, run it again and it picks up where it left off:

   ```bash
   python3 app.py ingest
   ```

5. Start the app and open **http://localhost:8000**:

   ```bash
   python3 app.py
   ```

Run the tests (no key needed):

```bash
python3 -m unittest discover -s tests -v
```

If `doctor` reports a model error, set `GEMINI_CHAT_MODEL` in `.env` to a model your key can use (see the Gemini models page). The embedding default is `gemini-embedding-001` at 768 dimensions.

## What's on screen

| Panel | What it shows | Stage |
|---|---|---|
| **Timeline** | Six stages light up live, each with its time in milliseconds | all |
| **Embedding map** | Every chunk as a dot (PCA of its embedding). Your question appears as ◆, with lines to the chunks sent to the model | Represent |
| **Your question as numbers** | The first 96 numbers of the query embedding. Compare Gemini (dense) with TF-IDF (almost all zeros) | Represent |
| **Retrieval face-off** | Keyword (BM25), vector (cosine), hybrid (RRF) and graph results side by side. Disagreements are badged | Retrieve |
| **Knowledge graph** | The entities your question names, the facts 1–2 relationships away, and which of those facts were sent to the model | Represent + Retrieve |
| **Prompt inspector** | The exact system and user text the model receives, with token counts | Generate |
| **Answer** | Streamed answer. Citations are checked: green = sent to the model, red = made up or not sent | Generate + Check |
| **Chunking lab** | Re-chunk live (paragraph or fixed size, overlap). Shows how many new embeddings a rebuild would cost | Import |
| **Check mode** | Prepared questions, including one the documents can't answer, with pass/fail verdicts | Check |
| **Live event trace** | Every raw event from the server as it arrives | all |

## Class demo script (about 5 minutes)

1. **"Which chunks get found?"** Ask *Why shouldn't I compare vectors made by two different embedding models?* Point out the timeline, the ◆ on the map, and the three retrieval columns.
2. **Meaning vs. words.** Ask a paraphrase like *My RAG app is broken. What should I check first?* Look for an **only vector** badge, then switch **Vectors → TF-IDF** and ask again to see what a trained model adds.
3. **Grounding.** Click a green citation chip. The source chunk lights up in the face-off and on the map.
4. **Hallucination.** Turn **RAG off** and ask the same question. The answer can't be checked against anything. Turn RAG back on.
5. **Honest "I don't know."** Ask *What grade do I need on the final exam to pass IS373?* The model should abstain.
6. **Chunking matters.** In the chunking lab, drag *Max words* to 40 and back to 300, watching the chunk count, then press **Apply**. Only new chunks get embedded.
7. **Check the system.** Run check mode. With the default free tier it pauses 4 seconds between questions.
8. **Graph vs. vector.** Switch **Documents** to the Harbor Club set (the professor's own lab fixtures), pick **Graph**, and ask *Does the secretary approve membership applications?* The knowledge graph panel shows the walk from *secretary* to *does not approve → membership applications*, and the answer cites it. Compare with **Vector** on the same question.

**If the classroom wifi fails:** the app switches to offline TF-IDF retrieval automatically, and any question answered live earlier replays its saved answer with a visible "replayed" label. Running steps 1–7 once the night before fills that cache.

## Files

```text
app.py                  web server (Server-Sent Events) + CLI: doctor / ingest / ask
glassbox/chunking.py    Stage 1: load documents, split into traceable chunks
glassbox/vectors.py     Stage 2: cosine similarity, TF-IDF, PCA for the map
glassbox/gemini.py      Gemini REST calls: batch embeddings + streamed generation
glassbox/bm25.py        keyword baseline (BM25)
glassbox/graph.py       knowledge graph: extract facts with Gemini, link entities, 2-hop traversal
glassbox/pipeline.py    the full pipeline as generators that yield live events
glassbox/store.py       SQLite: embedding cache (by text hash) + answer cache
static/                 the page (plain HTML/CSS/JS, no libraries, works offline)
data/corpora/           course = IS373 student handouts, club = lab fixtures
data/eval/              check-mode questions with expected sources
tests/                  unit tests + a fake Gemini server for wiring tests
```

See **[LEARN.md](LEARN.md)** for a stage-by-stage walkthrough of the code.

## Limits (be honest in the demo)

- Exact search over a few hundred vectors. That's fine here, but it isn't a vector database (no ANN index).
- The citation check confirms a cited chunk *was in the prompt*. It doesn't prove the chunk supports the sentence. Read it.
- The 2D map is a PCA projection, so distances are approximate. Ranking happens in the full 768 dimensions.
- The knowledge graph is extracted by an LLM, so it can miss facts or invent odd entities. Entity matching is simple ("secretary" reaches "club secretary", but "applications" and "membership applications" stay separate nodes). The graph helps most on the Harbor Club files, which are full of roles and relationships, and less on the conceptual handouts.
- Free-tier Gemini content may be used by Google to improve products. The corpora here are public course handouts and fictional fixtures only.
- **Deploys:** every push to `main` that changes this folder is tested, published to `ghcr.io`, and picked up by the droplet's updater within a few minutes (see [DEPLOY.md](DEPLOY.md)).
- No accounts. Locally it binds to `127.0.0.1` only. For hosting, the Docker image binds `0.0.0.0` inside the container and rate-limits the routes that spend Gemini quota. See **[DEPLOY.md](DEPLOY.md)**.

Documents in `data/corpora/` are copied from the public is373-rag repository (commit in `data/corpora/SOURCE_COMMIT`) for local teaching use.
