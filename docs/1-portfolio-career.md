# 1. Individual portfolio + career research

[← Back to index](../README.md)

**Stage:** Plan. The portfolio site has not been built. Everything below is research and design decisions.

## Posting records

These are four original employer postings across three role families. All four are internships I am eligible for as an NJIT IT student (NY/NJ area). For each one, the **responsibilities** are copied from the posting (employer facts). The **evidence** and **gap** columns are my own assessment (my hypotheses).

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

### P4. Star Mountain Capital: IT Intern (part-time, school year + summer)
- **Role family:** IT support / systems administration (close to P3's IT family, but hands-on support rather than security governance)
- **Source:** posting on NJIT's career platform (Handshake), https://njit.joinhandshake.com/jobs/12085913. It needs an NJIT Handshake login to view. Employer: Star Mountain Capital LLC, an asset management firm with 10–50 employees.
- **Accessed:** Dec 1, 2026. **Open:** the posting says "apply by Dec 30, 2026". This is my one currently open posting.
- **Location / eligibility:** onsite in New York, NY. Paid ($20–30/hr). Part-time during the school year (at least 15 hours a week), full-time in summer. US work authorization required. Minimum 3.5 GPA in core IT/CS coursework.
- **Qualifications (posting lists them under one heading, not split into required/preferred):** desktop support in a multi-office or remote workforce; building automations and/or applications; working knowledge of computer hardware and I/O; focused research skills; detail-oriented, with strong communication and people skills.
- **Three responsibilities:**
  1. On-site and remote desktop support: system and software installation, hardware tracking and record keeping.
  2. Software updates, network connectivity troubleshooting and server administration in a Windows 11 / Microsoft 365 environment (also printers, laptops, desktops and networked copiers).
  3. Present designs of proposed functionality improvements to the team.
- **Existing evidence:** server administration on my own DigitalOcean droplet (SSH keys only, firewall, Traefik, DNS; [my-server-studio](https://github.com/DylanJHrusko/my-server-studio)). "Building automations and/or applications": CI/CD automation in [trifffling-site](https://github.com/DylanJHrusko/trifffling-site) and the RAG Glass Box app. Communication and people skills: 8 years as a Starbucks shift supervisor training staff.
- **Gap:** my server work is Linux. I have no documented experience supporting users in a Windows 11 / Microsoft 365 environment, and no hardware or asset-tracking examples. I am studying for the CCNA, which covers network troubleshooting, but I have not finished it.
- **Next action (by Dec 15, 2026):** write a short "troubleshooting log" case study from my own server work (symptom → diagnosis → fix → record). It would show the support and record-keeping habits this posting asks for.

### FDE reference role
- **Posting:** Palantir Technologies, Forward Deployed Software Engineer (team "Delta"), https://jobs.lever.co/palantir/dab396d4-2f14-4796-aac0-0d82883dccf0
- **Accessed:** Dec 1, 2026 (the posting was live and showed an Apply button). Palantir's own page says it "pioneered" the FDSE role, which is why I picked it as the reference.
- **Location / terms:** New York, NY. Full-time, hybrid. Estimated salary $135,000–$200,000 a year. Travel up to 25% to client sites.
- **Required:** 1+ years of relevant post-college work experience; a strong engineering background (CS, math, software engineering, physics, data science); strong coding in Python, Java, C++, TypeScript/JavaScript or similar.
- **Valued:** an analytical approach to data structures, storage systems, cloud infrastructure and front-end frameworks; curiosity about large-scale data; working well with technical and non-technical people while objectives change.
- **Three responsibilities:**
  1. Develop custom applications tailored to customer needs.
  2. Wrangle large-scale data and use AI to improve critical operations.
  3. Engage directly with customer stakeholders, from technical teams to executives, and drive projects from idea to deployment.
- **How I use it:** this is a **senior reference, not a role I qualify for now**. I don't meet the "1+ years post-college" requirement. It shows where directions A and B meet: building an app (A) over a customer's data with AI (B), then deploying it and explaining it to non-technical people (my supervisor experience, P3/P4).
- **Skills to build toward it:** a deployed app that a non-technical person actually uses; a case study that explains a technical decision to a non-technical reader; experience on one major cloud platform.

## Two directions compared

| | **A. Application / backend development** (P1) | **B. Data / retrieval engineering** (P2) |
|---|---|---|
| What the postings ask for (facts) | Git, CI/CD, REST APIs, testing, GenAI is a plus | Data pipelines, Python/SQL, GCP |
| My strongest evidence | CI/CD to QA and production (trifffling-site); FastAPI app; REST and WebSocket work during my FIQ AI internship | RAG import pipeline with stable chunk IDs and an embedding cache |
| My biggest gap | Major cloud platforms (AWS/Azure) | GCP, R, pipeline orchestration |
| Fit with this course | Strong: the portfolio and RAG app are both web apps | Strong: RAG is a retrieval and data problem |
| Eligibility | Open to sophomores and juniors (wider window) | Rising seniors and Master's students only |

The IT direction (P3 security, P4 support/sysadmin) is a third option I am keeping in view. For now it supplies evidence (server hardening and administration) rather than serving as the target. P4 is also the one posting that is open right now, and it is part-time during the school year, so it fits my schedule before summer 2027.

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
| Server administration and network troubleshooting | P4 | Same droplet: DNS, Traefik routing, firewall rules (Linux only; no Windows/M365 yet) | Deployment case study; planned troubleshooting log |
| Present designs of proposed improvements to the team | P4 | RAG record: alternatives compared before each decision (vector vs. graph, two layouts) | RAG case study, "Decisions" section |

## Portfolio page outline

**Status: observed hosted, Dec 8, 2026, at https://trifffling.com.**

**Decision (changed from the plan):** I built it as a static site on my existing trifffling-site pipeline (nginx, QA → production) instead of the App Studio FastAPI app. The pipeline was already tested and hosted, and the portfolio has no server-side features to need FastAPI. It keeps Layout 2 (home + case-study pages). Code: [trifffling-site](https://github.com/DylanJHrusko/trifffling-site) ([PR #5](https://github.com/DylanJHrusko/trifffling-site/pull/5)).

**Pages:**
- Home: intro, target role, projects, the FIQ AI internship, education, skills, contact.
- Group case study: [Coverage](https://trifffling.com/projects/coverage.html), with Alex Wiemer. The ownership table comes from the group record.
- Individual case study: [RAG Glass Box](https://trifffling.com/projects/rag-glass-box.html).
- Infrastructure case study: [self-hosted server & CI/CD](https://trifffling.com/projects/self-hosted-ci.html).

**Update, Dec 8, 2026 (later):** I removed the RAG Glass Box and self-hosted CI/CD case studies from the portfolio for now, because I'm rebuilding RAG Glass Box into a better RAG app. The site now features Coverage (group) and Baseline. That change went out through [PR #6](https://github.com/DylanJHrusko/trifffling-site/pull/6) and deployed automatically. The two removed pages now return 404. The RAG app itself is still running at https://rag.trifffling.com and is documented in [section 2](2-rag-technical.md).

**Privacy:** no phone number, email address or home town on any page. LinkedIn and GitHub are the contact routes.

**Checks (Dec 8, 2026):**
- **Local:** the real nginx image with the production security headers.
  - Site tests: 7/7 pass.
  - No console or CSP errors.
  - A scan found no phone, email or town text, and no inline scripts or styles.
  - Every internal link and anchor resolves, and every external link returns 200 (LinkedIn blocks automated requests, so I opened it by hand).
- **Phone (local, 375 px wide):** no sideways scrolling on any of the four pages, and no tap target under 24 px. Two problems found and fixed: the sticky header took two rows on a phone (now it scrolls away), and the case-study layout overflowed by 5 px (grid fix).
- **Keyboard (local):** the first Tab shows "Skip to content"; Enter jumps past the menu; the next Tab lands on the first call to action with a visible 3 px focus outline.
- **CI:** [PR #5](https://github.com/DylanJHrusko/trifffling-site/pull/5) checks passed. The `main` and `qa` runs passed, including the step that waits for the live site to report the new commit.
- **Hosted:** trifffling.com serves commit `d89909e`, and all four pages return 200.

**Problem found while deploying:** my site's updater (WUD) checked Docker Hub every minute for two containers, using up Docker Hub's anonymous limit (100 pulls/hour per IP; 0 remaining when measured). So the server never saw new images, and every deploy step timed out after 10 minutes. **Decision:** publish to GitHub's container registry, like the Coverage app, using the workflow's own token, and check every 2 minutes. **Retest:** a test push to `qa` went live automatically about 2.5 minutes later, and the run was green.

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

**Status: partly done.**

**Feedback received (Dec 1, 2026):** my classmate **Alex Wiemer** reviewed my work and told me it works the same as his.
- **Decision:** no change yet. This is a general confirmation that my record and app match his.
- **Not yet answered:** the three specific questions below. I'll ask him for one sentence on each and record the answers here, with any change and a GitHub issue if something changes.

The questions:
1. Does the target reader (app/backend intern recruiter) follow from the postings (P1–P4)?
2. Does the featured evidence answer the responsibilities in the map?
3. Which parts are employer facts, and which are my guesses about fit?

## Changed / checked / next

- **Changed:** created this record and chose a provisional target and layout. **Dec 1, 2026:** added P4 (Star Mountain Capital IT Intern), a currently open posting, with two map rows for it, and saved the FDE reference posting (Palantir FDSE).
- **Checked (observed):** reread the saved original postings. On Nov 17, 2026, I rechecked the live URLs: Regeneron's page returns "Page Not Found", Guardian's deadline (Nov 13) has passed, and LS Direct's deadline (Oct 30) has passed.
- **Checked (observed), Dec 1, 2026:** read the P4 posting on Handshake; it is open until Dec 30, 2026.
- **Checked (observed), Dec 1, 2026:** read the Palantir FDSE reference posting on Lever; it was live.
- **Peer, Dec 1, 2026:** Alex Wiemer reviewed my work and said it works the same as his (general confirmation; the three specific questions are still to answer).
- **Next:** write the P4 troubleshooting log (Dec 15), run the peer check, and build the home page and RAG case study for Build (Nov 24).
