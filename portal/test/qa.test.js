"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const C = require("../catalog.js");
const { startApp, flush, fixtureJson } = require("./fakedom.js");
const location = { href: "http://127.0.0.1:8466/", hostname: "127.0.0.1", search: "?catalog=https://example.invalid/other.json" };
const file = (name) => ({url: "http://127.0.0.1:8466/artifacts/" + name, version: "2.0.0", size: 40, sha256: "a".repeat(64)});
const android = () => ({game: {version: "3.5.0", package: "com.durango.offserver", builds: {"arm64-v8a": {...file("game.apk"), version_code: 30500}}}, launcher: {...file("launcher.apk"), version_code: 12}});

test("QA fetches only bundle manifests/catalog; missing artifacts never become public downloads", async () => {
  const app = startApp({"servers-v3.json": fixtureJson("s1.json")}, {qa: true, location});
  await flush();
  assert.equal(app.$("list").byClass("card").length, 2);
  assert.ok(app.calls.some(c => c.url === "android.json"));
  assert.ok(app.calls.some(c => c.url === "pc-launcher.json"));
  assert.ok(app.calls.every(c => !c.url.includes("github") && !c.url.includes("example.invalid")));
  for (const id of ["dl-pc", "dl-and"]) {
    assert.equal(app.$(id).getAttribute("href"), null);
    assert.equal(app.$(id).getAttribute("aria-disabled"), "true");
  }
});

test("QA catalog failure does not fall back to production", async () => {
  const app = startApp({}, {qa: true, location});
  await flush();
  assert.match(app.$("list").textContent, /โหลดรายชื่อเซิร์ฟไม่ได้/);
  assert.deepEqual(app.calls.map(c => c.url).sort(), ["android.json", "pc-launcher.json", "servers-v3.json"]);
});

test("QA links select the matching server for launcher and existing web play", async () => {
  const raw = fixtureJson("s1.json");
  const app = startApp({"servers-v3.json": raw, "android.json": android(), "pc-launcher.json": file("launcher.exe")}, {qa: true, location});
  await flush();
  for (const s of C.parseCatalog(raw).servers) {
    app.$("list").byClass("go").find(b => b.getAttribute("aria-label") === "เล่น " + s.name.th).click();
    assert.equal(app.$("play-launcher").getAttribute("href"), "durango://play/" + s.id);
    assert.equal(app.$("play-web").getAttribute("href"), s.links.playWeb);
  }
  assert.equal(app.$("dl-and").getAttribute("href"), android().launcher.url);
  assert.equal(app.$("dl-pc").getAttribute("href"), file("launcher.exe").url);
});

test("QA rejects old versions, missing hashes, public paths and other origins", () => {
  for (const change of [{version: "1.9.0"}, {sha256: ""}, {size: 0}, {url: "https://github.com/a/b/releases/download/v1/launcher.apk"}, {url: "http://127.0.0.1:8466/not-artifact.exe"}, {url: "http://127.0.0.1:8466/artifacts/../old.exe"}]) {
    assert.equal(C.qaDownload({...file("launcher.exe"), ...change}, location), false);
  }
  const old = android(); old.game.version = "3.4.0";
  assert.equal(C.qaAndroid(old, location), false);
  const oldCode = android(); oldCode.game.builds["arm64-v8a"].version_code = 30400;
  assert.equal(C.qaAndroid(oldCode, location), false);
  const oldLauncher = android(); oldLauncher.launcher.version_code = 11;
  assert.equal(C.qaAndroid(oldLauncher, location), false);
});

test("QA refuses an otherwise valid launcher paired with the old game", async () => {
  const old = android(); old.game.version = "3.4.0";
  const app = startApp({"android.json": old}, {qa: true, location});
  await flush();
  assert.equal(app.$("dl-and").getAttribute("href"), null);
});

test("QA requires an ARM game build that the launcher parser can consume", async () => {
  for (const abis of [["x86"], ["x86_64"], ["x86", "x86_64"]]) {
    const manifest = android();
    const build = manifest.game.builds["arm64-v8a"];
    manifest.game.builds = Object.fromEntries(abis.map(abi => [abi, build]));
    assert.equal(C.qaAndroid(manifest, location), false, abis.join(","));
    const app = startApp({"android.json": manifest}, {qa: true, location});
    await flush();
    assert.equal(app.$("dl-and").getAttribute("href"), null);
  }
  for (const abi of ["arm64-v8a", "armeabi-v7a"]) {
    const manifest = android();
    manifest.game.builds = {[abi]: manifest.game.builds["arm64-v8a"]};
    assert.equal(C.qaAndroid(manifest, location), true, abi);
  }
});

test("QA accepts a percent-encoded artifact basename without treating it as a fragment", () => {
  assert.equal(C.qaDownload(file("launcher%23rc.exe"), location), true);
  assert.equal(C.qaDownload(file("launcher#rc.exe"), location), false);
});

test("approved portal layout uses the root QA files and root artifacts, ignoring query overrides", async () => {
  const nestedLocation = {...location, href: "http://127.0.0.1:8466/portal/?catalog=https://example.invalid/other.json"};
  const manifest = android();
  const app = startApp({"../servers-v3.qa.json": fixtureJson("s1.json"), "../android-qa.json": manifest, "../pc-launcher-qa.json": file("launcher.exe")}, {qa: true, qaLayout: "portal", location: nestedLocation});
  await flush();
  assert.equal(app.$("list").byClass("card").length, 2);
  assert.equal(app.$("dl-and").getAttribute("href"), manifest.launcher.url);
  assert.equal(app.$("dl-pc").getAttribute("href"), file("launcher.exe").url);
  assert.ok(app.calls.some(c => c.url === "../servers-v3.qa.json"));
  assert.ok(app.calls.every(c => !c.url.includes("github") && !c.url.includes("example.invalid")));
});

test("approved portal download links stay disabled on failed or stale manifests", async () => {
  const old = android(); old.game.version = "3.4.0"; old.launcher.version = "1.9.0";
  for (const routes of [
    {"../android-qa.json": 503, "../pc-launcher-qa.json": 503},
    {"../android-qa.json": old, "../pc-launcher-qa.json": {...file("old.exe"), version: "1.9.0"}}
  ]) {
    const app = startApp(routes, {qa: true, qaLayout: "portal", location: {...location, href: "http://127.0.0.1:8466/portal/"}});
    await flush();
    for (const id of ["dl-pc", "dl-and"]) {
      assert.equal(app.$(id).getAttribute("href"), null);
      assert.equal(app.$(id).getAttribute("aria-disabled"), "true");
    }
    assert.ok(app.calls.every(c => !c.url.includes("github")));
  }
});

test("QA metadata matches the launcher's exact version policy, not a filename suffix", () => {
  assert.equal(C.qaDownload({...file("launcher-qa.apk"), version: "2.0.0"}, location), true);
  for (const version of ["1.9.0-qa", "2.0.0-qa", "2.0.0-debug", "2.0.1-qa", "2.0.0-qa-other"]) {
    assert.equal(C.qaDownload({...file("launcher.apk"), version}, location), false);
  }
});
