# 1. Individual portfolio + career research

[← Back to index](../README.md)

**Stage:** Plan. The portfolio site has not been built. Everything below is research and design decisions.

## Posting records

These are three original employer postings across three role families. All three are internships I am eligible for as an NJIT IT student (NY/NJ area). For each one, the **responsibilities** are copied from the posting (employer facts). The **evidence** and **gap** columns are my own assessment (my hypotheses).

### P1. Guardian Life: 2027 Summer Intern, Digital & Technology, Application Development
- **Role family:** application / software development
- **URL:** https://guardianlife.wd5.myworkdayjobs.com/Guardian-Life-Careers/job/New-York/XMLNAME-2027-Guardian-Summer-Intern--Digital---Technology---Application-Development_R000110209 (Req R000110209)
- **Accessed:** Oct 29, 2026. **Rechecked Nov 17, 2026:** the Workday page needs JavaScript and showed no text to my fetch tool. The posting listed an application deadline of Nov 13, 2026, so it is probably closed now.
- **Location / eligibility:** New York, NY; Holmdel, NJ; Bethlehem, PA. Current juniors (graduating Dec 2027 or May 2028) or sophomores. Paid, 10 weeks, May 27 to Aug 6, 2027.
- **Required:** familiarity with Git, CI/CD, application architecture, RESTful APIs, and how browser, service and database layers interact; analytical and problem-solving skills.
- **Preferred:** Agile experience; basic understanding of GenAI and LLMs; cloud (AWS or Azure).
- **Three responsibilities:**
  1. Design, develop, test and deploy applications (frontend, backend/API or mobile), possibly using cloud or GenAI.
  2. Follow best practices for coding, testing and documentation.
  3. Develop proofs of concept on a modern stack.
- **Existing evidence:** [trifffling-site](https://github.com/DylanJHrusko/trifffling-site): a GitHub Actions CI/CD pipeline that deploys Docker images to QA and production on a DigitalOcean droplet. [my-app-studio](https://github.com/DylanJHrusko/my-app-studio): a FastAPI app with tests.
- **Gap:** no cloud-provider experience beyond a single DigitalOcean droplet (no AWS or Azure).
- **Next action (by Nov 24, 2026):** deploy the RAG app with a real GenAI call behind CI, and write it up as a case study.

### P2. LS Direct: Data Engineering Intern (Summer 2027)
- **Role family:** data / retrieval engineering
- **Source:** posting on NJIT's career platform (Handshake), saved Oct 13, 2026. Company site: http://www.lsdirect.com/
- **Accessed:** Oct 13, 2026. The posting said "apply by Oct 30, 2026", so it is closed now. I kept my saved copy, which is private and not published.
- **Location / eligibility:** hybrid, Suffern, NY. Jun 7 to Aug 13, 2027. US work authorization required. Rising undergraduate senior or Master's student in CS, data engineering, software engineering or a related field.
- **Required / preferred:** the summary names Jira, Confluence, GCP, Python, R and SQL. My saved copy does not separate required from preferred, so I am treating all of them as "named skills". *(Assumption.)*
- **Three responsibilities:**
  1. Build and maintain data pipelines that support marketing operations.
  2. Support backend data processes.
  3. Work with the team's tools (Jira, Confluence, GCP).
- **Existing evidence:** the RAG Glass Box import pipeline ([`rag-glass-box/glassbox/chunking.py`](../rag-glass-box/glassbox/chunking.py), [`store.py`](../rag-glass-box/glassbox/store.py)). It loads documents, cleans them, chunks them, gives each chunk a stable ID, caches embeddings in SQLite, and only re-embeds chunks that changed.
- **Gap:** no GCP, no R, and no experience with a scheduled or orchestrated pipeline (for example Airflow).
- **Next action (by Dec 1, 2026):** add a repeatable `ingest` check (no duplicates on re-import) and document it as a data-pipeline case study.

### P3. Regeneron: 2027 Summer Intern, IT, Digital Enablement & Information Security
- **Role family:** IT / information security
- **URL:** https://careers.regeneron.com/en/jobs/r52561/2027-summer-intern-it-digital-enablement-information-security/ (Req R52561)
- **Accessed:** Oct 29, 2026. **Rechecked Nov 17, 2026: the page returns "Page Not Found".** The posting has been removed. I kept my saved copy.
- **Location / eligibility:** onsite in Tarrytown or Sleepy Hollow, NY, or Warren, NJ. Must be enrolled in a degree program. Relevant majors include IT, CS, IS and cybersecurity.
- **Required / preferred:** depends on the team. Security and cloud/data roles favor security frameworks, Python and SQL. Leadership is preferred.
- **Three responsibilities:**
  1. Help keep technology secure and well governed (security policy and standards, security reporting dashboards).
  2. Support security investigations and resilience programs.
  3. Communicate with non-technical partners and write documentation.
- **Existing evidence:** hardened my own server. SSH keys only, root login disabled, firewall configured, Traefik reverse proxy, DNS pointed from GoDaddy to DigitalOcean (server repo: [my-server-studio](https://github.com/DylanJHrusko/my-server-studio)). I also have 8 years as a Starbucks shift supervisor, training staff, which shows leadership and communication.
- **Gap:** no security certification (I am studying for the CCNA) and no hands-on work with security frameworks (NIST, ISO 27001).
- **Next action (by Dec 10, 2026):** add a short "security choices" section to the RAG app's hosting plan. It will cover keeping credentials on the server, keeping the database private and rate-limiting public requests.

### FDE reference role
The brief asks me to include a **Forward Deployed Engineer (FDE)** posting as a reference role. **Status: planned.** I have not yet saved and dated an original FDE posting.
- **Next action (by Nov 19, 2026):** save one original FDE posting with its URL and access date, and list three responsibilities. I will treat it as a senior reference showing skills to build, not as a role I qualify for now.

## Two directions compared

| | **A. Application / backend development** (P1) | **B. Data / retrieval engineering** (P2) |
|---|---|---|
| What the postings ask for (facts) | Git, CI/CD, REST APIs, testing, GenAI is a plus | Data pipelines, Python/SQL, GCP |
| My strongest evidence | CI/CD to QA and production (trifffling-site); FastAPI app; REST and WebSocket work during my FIQ AI internship | RAG import pipeline with stable chunk IDs and an embedding cache |
| My biggest gap | Major cloud platforms (AWS/Azure) | GCP, R, pipeline orchestration |
| Fit with this course | Strong: the portfolio and RAG app are both web apps | Strong: RAG is a retrieval and data problem |
| Eligibility | Open to sophomores and juniors (wider window) | Rising seniors and Master's students only |

The security direction (P3) is a third option I am keeping in view. For now it supplies evidence (server hardening) rather than serving as the target.

## Provisional target and reader

- **Target role (provisional):** **Application / backend development intern, with GenAI.** Reasons: P1's required skills match the evidence I already have (CI/CD, REST, testing), its eligibility window includes me now, and its "GenAI is a plus" line ties directly to the RAG app. Direction B stays my second choice. The RAG case study supports both.
- **Target reader:** a technical recruiter or engineering hiring manager screening NY/NJ software and technology internships.
- **What they should understand and do:** within one minute, see that I can build, test and deploy a working web app with an LLM in it. Then open the RAG case study or the live demo, and reach me through the contact link.
- **Assumption to test:** that recruiters for these roles care more about a deployed, tested project than about a list of skills. The peer check below tests whether this follows from the postings.

## Responsibility-to-evidence map

| Employer responsibility (fact) | Posting | My evidence | Portfolio location |
|---|---|---|---|
| Design, develop, test and deploy applications, possibly with GenAI | P1 | RAG Glass Box: a Gemini RAG app with 20 unit tests (observed locally Nov 17) | RAG case study + live demo link |
| Follow best practices for coding, testing and documentation; work with CI/CD | P1 | trifffling-site: GitHub Actions → Docker → QA and production | "Deployment" case study |
| Build and maintain data pipelines | P2 | RAG import: load, clean, chunk with stable IDs, cached embeddings | RAG case study, "Import" section |
| Keep systems secure and well governed | P3 | Hardened droplet: SSH keys only, root disabled, firewall, Traefik | Short section in the Deployment case study |

## Portfolio page outline

**Status: planned.** It will reuse the App Studio FastAPI app, brand, server and CI where that fits. Public pages will not require a login. Import and admin actions stay restricted on the server.

1. **Home / accurate introduction:** IT student at NJIT, target role, one-line proof (a deployed RAG app), contact button.
2. **Case study: individual RAG app.** Problem, architecture, one traced question, evaluation results, limits. Link to the working app (planned for Build).
3. **Case study: group content system.** What the team built, with **my own contribution** clearly identified.
4. **Case study: deployment / CI/CD.** trifffling-site pipeline and server hardening.
5. **Code and demos:** GitHub repo links, labeled as finished, in progress or learning project.
6. **Resume / GitHub / LinkedIn:** links and a PDF resume.
7. **Contact:** a professional contact route (email link). No account required.

Planned features, simulated data (for example the fictional Harbor Club corpus) and learning projects will be labeled honestly on the page.

## Two layouts compared

Both layouts use the same content above.

| | **Layout 1: single long page** (sections stacked, anchor nav) | **Layout 2: home + separate case-study pages** |
|---|---|---|
| Recruiter speed | Everything on one scroll | Home page is a short summary; one click to depth |
| Room for evidence (traces, screenshots) | Gets very long | Each case study gets its own page |
| Linking from a resume or application | One URL only | Can link straight to the RAG case study |
| Build effort in FastAPI | One template | One base template + one page per case study |

**Decision: Layout 2 (home + case-study pages).** The RAG case study needs space for a traced question and evaluation table. Being able to link it directly from a resume fits the target reader. **Next check:** time how long a peer takes to find the RAG demo link from the home page (target: under 30 seconds).

## Peer check

**Status: planned. Not done yet.** I will ask a classmate:
1. Does the target reader (app/backend intern recruiter) follow from the three postings?
2. Does the featured evidence answer the responsibilities in the map?
3. Which parts are employer facts, and which are my guesses about fit?

I will record their feedback, my decision and any changes here, and open a GitHub issue for any change.

## Changed / checked / next

- **Changed:** created this record and chose a provisional target and layout.
- **Checked (observed):** reread the saved original postings. On Nov 17, 2026, I rechecked the live URLs: Regeneron's page returns "Page Not Found", Guardian's deadline (Nov 13) has passed, and LS Direct's deadline (Oct 30) has passed.
- **Next:** save an FDE reference posting (Nov 19), add one posting that is currently open, run the peer check, and build the home page and RAG case study for Build (Nov 24).
