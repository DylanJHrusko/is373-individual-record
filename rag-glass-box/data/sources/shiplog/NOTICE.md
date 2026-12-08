# Ship Log source documents: attribution and licenses

These files are unmodified copies of pages from three open-source documentation projects, fetched at pinned commits by [`scripts/fetch_docs.py`](../../../scripts/fetch_docs.py) on December 8, 2026. `manifest.json` lists every page with its original path and official URL.

| Folder | Source | Commit | License |
|---|---|---|---|
| `k8s/`, `k8s-glossary/` | Kubernetes Documentation, © The Kubernetes Authors ([kubernetes/website](https://github.com/kubernetes/website)) | `91e8a7c` | [CC BY 4.0](k8s/LICENSE) |
| `docker/` | Docker Documentation, © Docker Inc. ([docker/docs](https://github.com/docker/docs)) | `14f1c00` | [Apache License 2.0](docker/LICENSE) |
| `traefik/` | Traefik Documentation, © Traefik Labs ([traefik/traefik](https://github.com/traefik/traefik), `docs/`) | `43b2775` | [MIT](traefik/LICENSE) |

**Changes made by Ship Log:** when the app imports these pages, it removes site markup (Hugo shortcodes, MkDocs admonitions, front matter) and splits the text into passages. Each passage links back to its official page. The files in this folder are kept exactly as fetched.

Ship Log is a student project for NJIT IS 373 and is not affiliated with or endorsed by the Kubernetes project, Docker Inc. or Traefik Labs.
