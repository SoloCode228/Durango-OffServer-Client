# Isolated portal QA bundle

This prepares files only. It does not publish, merge, configure nginx, or change any
live manifest. Base: portal-v3 `e67f3bc16dff1f308a71cc9fce02021c322d0e0e`,
including catalog-v3 `1d145ab667ced45fde2f94bd1c4157baadf95bb7`.

## Legacy manifests are frozen separately

Repository-root `servers.json` and `servers-v2.json` remain byte-identical to
the PR base above pending actual launcher 1.9/game 3.4 HTTPS compatibility tests.
Read-only GETs of their public main URLs on 30 November 2026 at 01:18 Bangkok
matched that base and origin/main `cd8152b442bd78712708a219dcb856845606d7be`.
This is an observed comparison, not an assumption that source equals deployment.
No earlier base-vs-live legacy difference was found.

- `servers.json`: 254 bytes, SHA256 `43f649fecb825285496cc4e0e1c9c461de7160fb26ed6191266eadc6c6d074d5`
- `servers-v2.json`: 441 bytes, SHA256 `fb42c5b308175037d034895d131f93606af01b2f863218aae9e88da43b056830`

The QA v3 catalog uses the new distinct HTTPS gateways. Inside an isolated QA
bundle, v1/v2 are generated from that QA v3 and therefore intentionally differ
from the frozen repository-root legacy lists. Do not publish these QA-derived
files as legacy updates. The generator refuses writes at the repository root;
its `--check` there reports the intentional difference with exit 1. Use the
legacy-freeze tests below for root files, and `--check --root` for a QA bundle.

## Preview before game/launcher artifacts arrive

```powershell
python tools/build_qa_portal.py --catalog servers-v3.json --out ../qa-preview --base-url http://127.0.0.1:8466/
python -m http.server 8466 --bind 127.0.0.1 --directory ../qa-preview
```

Open `http://127.0.0.1:8466/portal/?catalog=/servers-v3.qa.json` on the tester's
own host. The approved layout has `portal/`, `servers-v3.qa.json`, `android-qa.json`,
`pc-launcher-qa.json`, and `artifacts/` at the origin root. The tester receives
the bundle through the approved private transfer channel and runs the server
locally. For their Android device/emulator, the device owner runs:

```powershell
adb reverse tcp:8466 tcp:8466
```

Loopback is not a remote link to another tester's host. Do not bind publicly.
The CLI defaults to this nested layout; `--layout flat` supports earlier previews.
The root also contains byte-identical local aliases `servers-v3.json`,
`android.json` and `pc-launcher.json` for signed QA builds pinned to the earlier
local filenames. `bundle.json` records every alias and hash. They are files in
the local bundle, never a fallback or redirect to public manifests. A QA build
must still use the loopback URLs, never raw GitHub main.
The nested Android manifest has an empty `manifest_url` and no mirrors: the
launcher's QA policy pins its initial URL and rejects relocation, so neither
alias tries to move the launcher to the other filename.

The generated page has a QA marker, reads only its fixed bundle catalog and
manifests, ignores `?catalog=`, and never falls back to public main. Missing
artifacts mean disabled downloads, including before JavaScript runs. This is a
portal preview, not a completed launcher/game acceptance test.

## Assemble the producer artifact set

Receive `android.json` and `pc-launcher.json` metadata from the artifact authors,
plus the named files in one artifact directory. Do not invent download URLs,
hashes, version codes, package IDs, or signature results. The Android manifest
must contain game 3.5.0/code30500 with package `com.durango.offserver`, and launcher
2.0.0/code12. The current launcher QA policy requires that exact metadata version;
a `-qa` artifact filename is not a `versionName` suffix. If the build owner changes
that policy, align and re-test both readers before marking a different version ready.
At least one game build must be arm64-v8a or armeabi-v7a, matching the launcher
parser; x86-only input cannot be ready. PC launcher must be 2.0.0.
File basenames must match decoded producer URLs; output URLs encode the basename
so characters such as `#` remain part of the filename, not a URL fragment.

```powershell
python tools/build_qa_portal.py --catalog C:/approved/servers-v3.qa.json --android C:/producer/android.json --pc C:/producer/pc-launcher.json --artifacts C:/producer/artifacts --out C:/qa/new-bundle --base-url http://127.0.0.1:8466/
```

The input directories above are placeholders; use the actual producer files.
Output must be a new directory. The builder preserves the catalog bytes exactly,
verifies local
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

The root `pc-launcher-qa.json` is download metadata (`version/url/size/sha256`).
It is not the executable's `launcher-qa.json` configuration. That separate file
lives beside the PC executable and requires `catalog_url`, `account_api`,
`account_server`, game `version`, game files `manifest_url`, and game `zip_url`.
The builder does not fabricate that profile while the PC game artifacts are pending.
Android's signed QA variant uses `qaManifestUrl` pointing to `android-qa.json`,
`qaCatalogUrl` pointing to `servers-v3.qa.json`, `qaAccountApi` ending in `/id/api`,
and `qaAccountServer`. Launcher source `23578bfd` permits cleartext HTTP at the
Android application level (`usesCleartextTraffic="true"`); this is not an OS
loopback-only restriction. Build URL checks restrict manifest/catalog/account
configuration to HTTPS or loopback HTTP, and `QaPolicy` restricts artifact URLs
to the manifest origin. Those application checks do not restrict every Android
HTTP request. The local preview server separately binds to `127.0.0.1`.
The launcher author owns build flags, cache isolation and update behavior.
See the [cleartext scope review](https://github.com/SoloCode228/durango-team-shared/blob/cf83816d53e58d33cc473b1760caa46350817c45/autopilot/reviews/launcher308-cleartext-scope.md).
No network-policy change or runtime acceptance is implied by this description.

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
- Backend contract confirms the common ID API `https://admin.dorangu.tech/id/api/game`
  with audience `CloseBeta`. Keep `id_service.web` at the base
  `https://play.dorangu.tech/id`; the portal appends `/play`. Login, refresh and
  logout are POST routes below the game API. This is a source/config contract,
  not proof of successful launcher login; `id_service_verified` stays false until
  runtime verification. No SSO rollout or production ID merge is part of this work.
- Backend owners confirmed distinct Renewal HTTPS paths on 30 November:
  main `https://play.dorangu.tech/id/gw` routes to 8290 and Supporter
  `https://play.dorangu.tech/id/gw-sup` routes to 8292. This QA branch uses those
  two paths; Classic remains `https://play-classic.solocode.co/gw`. Bake the
  exact frozen QA catalog bytes into replacement game builds and record their
  SHA256. Do not substitute one URL for both lanes, because the game's
  duplicate-URL guard removes a lane. Native PC/Android use
  the gateway for HTTP accounts/status but use TCP/UDP for the game frontend;
  WebGL uses WebSocket. HTTPS status alone does not verify either login transport.
- Classic status currently lacks CORS for portal/loopback. Missing online count
  is not zero players. The existing catalog `open` label is declared availability,
  not a successful health check. HTTPS gateway routing does not establish status
  CORS; online counts remain unverified until the backend origin policy permits them.
- Per backend coordination, `gateway.status_webgl` and Classic
  `gateway.launcher_route` need not be enabled for this portal/launcher. Origin
  configuration belongs to the backend test-stack owner; no production change.
- Final acceptance still needs real test-account login/ticket, correct server
  in backend logs, chat/keyboard behavior, and upgrade/downgrade protection.
- World entry remains on hold: the old Android no-embed candidate depends on
  backend bundle delivery with a reported Classic index 404 and Renewal
  size/CRC mismatch. The game owner is preparing an embedded replacement with
  the new catalog. Keep old artifacts for bounded offline/selection evidence,
  never label them a final world-ready set. Portal/deeplink/login/selection
  testing requires review of the new routing and an approved test window;
  this document does not authorize serving, installation or production changes.

## Checks

```powershell
node --test "portal/test/*.test.js"
python -m unittest tools/test_gen_server_lists.py tools/test_build_qa_portal.py -v
python tools/gen_server_lists.py --check --root ../qa-preview
```

Use the actual isolated bundle path for `--root`. A successful check there
verifies QA-derived content with CRLF/LF normalized, not synchronization of the
frozen root legacy files. It never rewrites the bundle. Artifact/catalog hashes
and alias equality remain separate exact-byte checks.

The unit fixtures contain clearly fake bytes/hashes for tests only. Never serve
those fixtures as real APK/EXE artifacts.
