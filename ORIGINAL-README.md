# Archived server-list and portal notes

## Server list

- `servers-v3.json` is the one source of the game's server list (servers, lanes, gateways, links).
- `servers-v2.json` and `servers.json` are generated from it for older clients. Do not edit them by hand.
- The tools need Python 3.10 or newer (standard library only).
- After changing `servers-v3.json`, run `python tools/gen_server_lists.py` to rewrite both files.
- Before every commit, run `python tools/gen_server_lists.py --check` (exit 0 = in sync; exit 1 names the file that differs or the catalog error).
- To have git run that check on every commit, run once per clone: `git config core.hooksPath tools/hooks`.
- Tests: `python -m unittest tools/test_gen_server_lists.py -v`.
- A push to `main` reaches players at once: clients and launchers read these files from `main`.

## Portal (solocode.co)

- `portal/` is the source of the solocode.co front page: a server picker with no build step and no npm.
- It reads `servers-v3.json` from raw GitHub (`main`). If that fails it falls back to the copy deployed next to the page.
- `portal/catalog.js` holds all the page logic and never touches the DOM. `portal/app.js` draws the page with `textContent` only.
- Tests (Node 20 or newer): `node --test "portal/test/*.test.js"`.
- Local preview: serve the repo root (`python -m http.server 8466 --bind 127.0.0.1`), then open `http://127.0.0.1:8466/portal/?catalog=/servers-v3.json`. `?catalog=` only works on localhost.
- Deploying to 76.13 happens only on the owner's order. Do not touch the nginx config.
- **Do not deploy until the account page answers 200.** The «สมัคร» and «เข้าสู่ระบบ» buttons both link to `<id_service.web>/play` from `servers-v3.json`: the Durango ID page with log-in, Discord sign-up and forgot-password. `<id_service.web>/signup` and `/login` returned 404 on 27 and 30 Nov 2026 (central ID plan 03 Task 11); point the buttons there only after both answer 200. Check from the repo root, and deploy only when the line prints `200`:

```bash
web=$(python -c "import json; print(json.load(open('servers-v3.json'))['id_service']['web'].rstrip('/'))"); echo "play $(curl -sL -o /dev/null -w '%{http_code}' "$web/play")"
```

- The same-origin `servers-v3.json` is a snapshot from deploy time. After the list on `main` changes (for example a server goes to `maintenance`), redeploy, or re-copy only that file (`scp servers-v3.json root@classic.solocode.co:/var/www/solocode-portal/`, also on the owner's order). Otherwise players see the old list whenever raw GitHub is unreachable.
- Deploy:

```bash
# stage: portal/ without test/, plus the root servers-v3.json as the same-origin fallback
rm -rf /tmp/portal-stage && mkdir /tmp/portal-stage && cp -r portal/. /tmp/portal-stage/ && rm -rf /tmp/portal-stage/test && cp servers-v3.json /tmp/portal-stage/
ssh root@classic.solocode.co 'cp -a /var/www/solocode-portal /var/www/solocode-portal.bak-$(date +%Y%m%d-%H%M)'
scp -r /tmp/portal-stage/. root@classic.solocode.co:/var/www/solocode-portal/
# rollback: ssh root@classic.solocode.co 'rsync -a --delete /var/www/solocode-portal.bak-<stamp>/ /var/www/solocode-portal/'
```
