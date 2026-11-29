# Isolated portal QA bundle

This prepares files only. It does not publish, merge, configure nginx, or change any
root public manifest. Base: portal-v3 `e67f3bc16dff1f308a71cc9fce02021c322d0e0e`,
including catalog-v3 `1d145ab667ced45fde2f94bd1c4157baadf95bb7`.

## Preview before game/launcher artifacts arrive

```powershell
python tools/build_qa_portal.py --catalog servers-v3.json --out ../qa-preview --base-url http://127.0.0.1:8466/
python -m http.server 8466 --bind 127.0.0.1 --directory ../qa-preview
```

Open `http://127.0.0.1:8466/` on the host running that server. A remote tester
needs the approved internal staging route from the backend owner; this loopback
address is not a link to this host from another computer. Do not bind publicly or
create a tunnel as part of this procedure.

The generated page has a QA marker, reads only the neighboring catalog and
manifests, ignores `?catalog=`, and never falls back to public main. Missing
artifacts mean disabled downloads, including before JavaScript runs. This is a
portal preview, not a completed launcher/game acceptance test.

## Assemble the producer artifact set

Receive `android.json` and `pc-launcher.json` metadata from the artifact authors,
plus the named files in one artifact directory. Do not invent download URLs,
hashes, version codes, package IDs, or signature results. The Android manifest
must contain game 3.5.0/code30500 with package `com.durango.offserver`, and launcher
2.0.0/code12. At least one game build must be arm64-v8a or armeabi-v7a, matching
the launcher parser; x86-only input cannot be ready. PC launcher must be 2.0.0.
File basenames must match decoded producer URLs; output URLs encode the basename
so characters such as `#` remain part of the filename, not a URL fragment.

```powershell
python tools/build_qa_portal.py --catalog C:/approved/servers-v3.qa.json --android C:/producer/android.json --pc C:/producer/pc-launcher.json --artifacts C:/producer/artifacts --out C:/qa/new-bundle --base-url https://APPROVED-INTERNAL-HOST/APPROVED-PATH/
```

The host/path above are placeholders, not an existing staging service. Use the
exact approved route. Output must be a new directory. The builder verifies local
file sizes and SHA256, copies those bytes, strips old history/public mirrors/layout
URLs, and rewrites artifact URLs inside this bundle. It generates v2/v1 from the
same v3. `bundle.json` records hashes and artifact readiness. This verification
does not parse APK signing/version metadata; the authors and device QA must verify
those separately. PC game packaging is outside this bundle; its owner must supply
the corresponding QA update contract.

The launcher build must also be configured for these URLs. A catalog URL alone
does not override Android release's update manifest or PC test mode restrictions.
Obtain the executable QA profile and no-public-fallback evidence from the launcher
author before installing or running the set.

## Acceptance and outstanding backend facts

- Select Classic / Renewal, verify the dialog contains exactly
  `durango://play/classic` / `durango://play/renewal`. Browser href inspection
  proves dispatch intent only; verify actual launch and selected server on PC/MuMu.
- Preserve `https://classic.solocode.co/play` and
  `https://play.dorangu.tech/id/play`. Backend `/play` reads `play.server`, not a
  `?server=` query override. HTTP 200 alone does not prove WebGL login or entry.
- The source catalog's `id_service.web` login/signup endpoints return 404; the
  updated portal base routes both account buttons to the existing `/play` page.
  This does not establish central-ID SSO readiness. Do not replace the ID host
  by guessing. Actual GET `/id/api/game/servers` on admin/play
  dorangu.tech returns CloseBeta; Classic `/api/game/servers` returns Classic.
  This does not prove shared accounts or cross-server ticket compatibility.
- Backend owner must supply the QA ID service, ticket methods/server names,
  and staging origin. Android ID-domain allowlist must match that confirmed host.
- Classic status currently lacks CORS for portal/loopback. Missing online count
  is not zero players. The existing catalog `open` label is declared availability,
  not a successful health check. Renewal HTTP status is skipped on the HTTPS portal.
- Per backend coordination, `gateway.status_webgl` and Classic
  `gateway.launcher_route` need not be enabled for this portal/launcher. Origin
  configuration belongs to the backend test-stack owner; no production change.
- Final acceptance still needs real test-account login/ticket, correct server
  in backend logs, chat/keyboard behavior, and upgrade/downgrade protection.

## Checks

```powershell
node --test "portal/test/*.test.js"
python -m unittest tools/test_gen_server_lists.py tools/test_build_qa_portal.py -v
python tools/gen_server_lists.py --check
```

The unit fixtures contain clearly fake bytes/hashes for tests only. Never serve
those fixtures as real APK/EXE artifacts.
