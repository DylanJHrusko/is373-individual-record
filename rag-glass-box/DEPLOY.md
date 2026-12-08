# Deploying RAG Glass Box to my droplet

This follows the same model as my `is373_ci_cd` calculator. GitHub Actions tests the app and builds one image, then smoke-tests that exact image. Only after that does it push the image to GitHub's container registry as `ghcr.io/dylanjhrusko/rag-glass-box:prod` and `:sha-<commit>`, using the workflow's own `GITHUB_TOKEN`. The droplet's WUD updater notices the new `:prod` digest and recreates the container; Traefik routes HTTPS to it. GitHub never gets an SSH key to the server. *(Until Dec 8, 2026 this used Docker Hub, whose anonymous pull limit kept blocking updates; see below.)*

```text
push to main → CI: unit tests → docker build → smoke test (health, commit, page, ask, 429, non-root)
             → docker push :sha-<commit> and :prod
droplet      → docker compose pull && up -d   (or the optional WUD updater polls :prod)
Traefik      → https://APP_HOST → container port 8000 on network hosting-web
```

## One-time setup

**1. Registry.** Nothing to set up: the workflow pushes with GitHub's built-in token, and the package inherits this public repo's visibility, so the droplet pulls it without logging in.

**2. DNS.** Add an A record for the hostname (for example `rag.trifffling.com`) pointing to the droplet. That's what I did for `calc.trifffling.com`.

**3. On the droplet** (over SSH as `dylanh`; `sudo` asks for my password):

```bash
sudo mkdir -p /opt/rag-glass-box/secrets && sudo chown "$USER" /opt/rag-glass-box && cd /opt/rag-glass-box
curl -fsSLO https://raw.githubusercontent.com/DylanJHrusko/is373-individual-record/main/rag-glass-box/compose.yaml
printf 'APP_HOST=rag.trifffling.com\nTRAEFIK_NETWORK=hosting-web\n' > .env     # no secrets in here
sudo docker network ls | grep hosting-web     # the existing Traefik network must already exist
```

**The Gemini key goes into a file that only the container's user can read.** It never goes into `.env`, an environment variable, the image, the repo or GitHub. `read -s` keeps it off the screen and out of shell history:

```bash
read -rsp "Gemini key: " K && printf '%s' "$K" | sudo tee secrets/gemini_api_key >/dev/null && unset K && echo
sudo chown 10001:10001 secrets/gemini_api_key && sudo chmod 400 secrets/gemini_api_key && sudo chmod 700 secrets
```

After this, even my own login can't read the key without `sudo`. The container gets it as a read-only file at `/run/secrets/gemini_api_key`.

**Strongly recommended: a separate, locked-down key for the server.** In AI Studio, create a new key just for the droplet. Then, in Google Cloud Console → APIs & Services → Credentials → that key:
- **Application restrictions → IP addresses:** `157.230.95.176`. Then a copied key is useless from anywhere else.
- **API restrictions:** only the "Generative Language API".
- **No billing account** on that project, so the worst case is running out of free quota, not a bill.

My laptop keeps its own key, and either one can be revoked without touching the other.

**4. Optional: seed the cache so the first start makes no Gemini calls.** Without a seed, the first start embeds 124 chunks and extracts the graph, paced for the free tier, which takes several minutes. The page shows "still building" until it finishes. To seed, copy my laptop's cache into the volume:

```bash
# laptop
scp rag-glass-box/data/glassbox.sqlite USER@DROPLET:/opt/rag-glass-box/
# droplet
sudo docker compose create prod
sudo docker compose cp glassbox.sqlite prod:/data/glassbox.sqlite
```

(If `cp` leaves the file owned by root, run `sudo docker compose run --rm --user 0 --entrypoint chown prod 10001:10001 /data/glassbox.sqlite`.)

## Deploy and verify

```bash
cd /opt/rag-glass-box
sudo docker compose pull && sudo docker compose up -d prod
curl -s http://127.0.0.1:8092/health          # loopback check on the server
curl -s https://rag.trifffling.com/health     # public check: expect "status": "ok" and the latest main commit
```

`/health` reports the commit the image was built from, so I can confirm the public site runs the commit CI just published.

## History: Docker Hub's `429 Too Many Requests` (why this moved to ghcr.io)

Anonymous pulls are limited per IP (100 an hour when this was observed on Dec 1, 2026), and anything else on the droplet that polls Docker Hub, such as another WUD updater, uses up the same allowance. What I did then:
- **Copy the exact image from a machine that has it** (no rebuild): `docker save dylanhrusko/rag-glass-box:prod | gzip > rag-image.tar.gz` → `scp` → `sudo docker load -i rag-image.tar.gz` → `sudo docker compose up -d --pull never prod`.
- **Long-term (done Dec 8, 2026):** moved publishing to `ghcr.io`, which has no such limit here, the same as the Coverage app and my trifffling-site.

## Replacing the Gemini key

On the droplet, run this in an interactive SSH session (`ssh -t`). It hides the key while you type, rewrites only the secret file, restarts the container, and runs a live test:

```bash
cd /opt/rag-glass-box && sudo -v && read -rsp "New key: " K && echo && printf '%s' "$K" | sudo tee secrets/gemini_api_key >/dev/null && unset K && sudo docker compose restart prod
```

Then revoke the old key in AI Studio.

## Updating

- **Manual:** after CI publishes, run `sudo docker compose pull && sudo docker compose up -d prod`.
- **Automatic (default):** the WUD updater that trifffling-site already runs on the droplet watches this container (labels `wud.watch` and `wud.trigger.include: docker.autodeploy`). It checks `ghcr.io` every 2 minutes and recreates `prod` with the same configuration when `:prod` changes. No second updater is needed.
- **Rollback:** `PROD_IMAGE=ghcr.io/dylanjhrusko/rag-glass-box:sha-<good-commit> sudo -E docker compose up -d prod`. Pause the shared updater first (`sudo docker stop trifffling-site-wud-1`), or it may move the container back to `:prod`. Note that pausing it also pauses trifffling.com's automatic deploys.

## What the hosted app does and doesn't protect

- The API key exists only in `secrets/gemini_api_key` on the server (UID 10001, mode 400, mounted read-only). It isn't an environment variable, so `docker inspect`, `docker compose config`, the container environment and the logs don't contain it. I checked all of those, plus every HTTP response and the image layers, on Dec 1, 2026. As a last line of defense, the app also replaces the key with `[redacted]` in anything it sends to a browser.
- Hosted mode (`PUBLIC_MODE=1`) turns off re-chunking, so visitors can't spend embedding quota or change the index for everyone. Switching between the two doc sets still works, because both are cached.
- The rate limit uses the address Traefik adds (the last `X-Forwarded-For` entry), so a fake header can't get around it.
- `ingest` is CLI-only. The container runs read-only, as UID 10001, with no Linux capabilities. Only the `/data` volume is writable.
- The routes that spend Gemini quota (`/api/ask`, `/api/check`, `/api/index`) are limited per client IP. The default is 20 units a minute; a check run costs 6 and a re-index costs 3. Over the limit, the app returns HTTP 429.
- **Limit:** the app keeps **one shared index**. If a visitor switches the doc set, the change applies to everyone until someone switches back. That's fine for a class demo, but not for a multi-user product.
- **Limit:** the free-tier Gemini quota is per Google project. A busy class demo can run out. Answers that already ran live replay with a visible "replayed" label.
