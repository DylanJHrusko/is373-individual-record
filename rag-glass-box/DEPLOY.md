# Deploying RAG Glass Box to my droplet

This follows the same model as my `is373_ci_cd` calculator. GitHub Actions tests the app and builds one image, then smoke-tests that exact image. Only after that does it push the image to Docker Hub as `dylanhrusko/rag-glass-box:prod` and `:sha-<commit>`. The droplet pulls the image and Traefik routes HTTPS to it. GitHub never gets an SSH key to the server.

```text
push to main → CI: unit tests → docker build → smoke test (health, commit, page, ask, 429, non-root)
             → docker push :sha-<commit> and :prod
droplet      → docker compose pull && up -d   (or the optional WUD updater polls :prod)
Traefik      → https://APP_HOST → container port 8000 on network hosting-web
```

## One-time setup

**1. GitHub secret.** In this repo, go to Settings → Secrets and variables → Actions and add `DOCKER_API_KEY`. It's the same kind of Docker Hub access token the calculator repo uses. On Docker Hub, the first push creates `dylanhrusko/rag-glass-box`. Keep it public, or the droplet will need `docker login` to pull.

**2. DNS.** Add an A record for the hostname (for example `rag.trifffling.com`) pointing to the droplet. That's what I did for `calc.trifffling.com`.

**3. On the droplet** (over SSH, as my non-root user, with `sudo` for Docker):

```bash
sudo mkdir -p /opt/rag-glass-box && sudo chown "$USER" /opt/rag-glass-box
cd /opt/rag-glass-box
curl -fsSLO https://raw.githubusercontent.com/DylanJHrusko/is373-individual-record/main/rag-glass-box/compose.yaml
cat > .env <<'EOF'
GEMINI_API_KEY=paste-key-here
APP_HOST=rag.trifffling.com
TRAEFIK_NETWORK=hosting-web
RATE_LIMIT_PER_MINUTE=20
EOF
chmod 600 .env
sudo docker network ls | grep hosting-web     # the existing Traefik network must already exist
```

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

## Updating

- **Manual:** after CI publishes, run `sudo docker compose pull && sudo docker compose up -d prod`.
- **Automatic (optional):** `sudo docker compose --profile updater up -d` starts WUD. It checks Docker Hub every 5 minutes and recreates `prod` when the `:prod` digest changes. It mounts the Docker socket, so its dashboard stays on `127.0.0.1:8093` (reach it with an SSH tunnel).
- **Rollback:** `PROD_IMAGE=dylanhrusko/rag-glass-box:sha-<good-commit> sudo -E docker compose up -d prod`. Stop WUD first, or it will move back to `:prod`.

## What the hosted app does and doesn't protect

- The API key exists only in the server's `.env` (mode 600). The browser never sees it.
- `ingest` is CLI-only. The container runs read-only, as UID 10001, with no Linux capabilities. Only the `/data` volume is writable.
- The routes that spend Gemini quota (`/api/ask`, `/api/check`, `/api/index`) are limited per client IP. The default is 20 units a minute; a check run costs 6 and a re-index costs 3. Over the limit, the app returns HTTP 429.
- **Limit:** the app keeps **one shared index**. If a visitor switches the doc set or applies new chunk settings, the change applies to everyone until someone switches back. That's fine for a class demo, but not for a multi-user product.
- **Limit:** the free-tier Gemini quota is per Google project. A busy class demo can run out. Answers that already ran live replay with a visible "replayed" label.
