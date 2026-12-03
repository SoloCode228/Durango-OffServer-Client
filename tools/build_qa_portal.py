"""Build an isolated, unpublished QA portal. Never modifies the public manifests.

Artifact inputs are producer manifests + their files. Missing producers yield disabled
downloads, never a public fallback. This verifies bytes, not APK signing or login.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urlparse, unquote, quote

from gen_server_lists import load_catalog, build_v1, build_v2

ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    hashed = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            hashed.update(block)
    return hashed.hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def prepare(catalog_path, out, base_url, android_path=None, pc_path=None, artifacts=None, layout="flat"):
    out = Path(out).resolve()
    if out.exists():
        raise ValueError("output must be a new directory; existing bundles are immutable")
    if layout not in ("flat", "portal"):
        raise ValueError("layout must be flat or portal")
    names = {"catalog": "servers-v3.qa.json", "android": "android-qa.json", "pc": "pc-launcher-qa.json"} if layout == "portal" else {"catalog": "servers-v3.json", "android": "android.json", "pc": "pc-launcher.json"}
    base = urlparse(base_url)
    if base.username or base.password or base.query or base.fragment or not base.hostname:
        raise ValueError("base URL must be an origin/path without credentials, query or fragment")
    if base.scheme != "https" and not (base.scheme == "http" and base.hostname in ("127.0.0.1", "localhost", "::1")):
        raise ValueError("base URL must use HTTPS, or HTTP on loopback")
    base_url = base_url.rstrip("/") + "/"
    catalog = load_catalog(str(catalog_path))
    if {s["id"] for s in catalog["servers"]} != {"classic", "renewal"}:
        raise ValueError("QA bundle must contain exactly classic and renewal")
    staged = {}

    def artifact(item):
        if not isinstance(item, dict) or not re.fullmatch(r"[a-fA-F0-9]{64}", item.get("sha256", "")):
            raise ValueError("producer artifact requires SHA256")
        name = unquote(urlparse(item.get("url", "")).path.rsplit("/", 1)[-1])
        if not name or name != Path(name).name or "/" in name or "\\" in name or ":" in name:
            raise ValueError("artifact filename is invalid")
        if artifacts is None:
            raise ValueError("--artifacts is required with producer manifests")
        source = (Path(artifacts).resolve() / name).resolve()
        if source.parent != Path(artifacts).resolve() or not source.is_file():
            raise ValueError("artifact file missing: " + name)
        if not isinstance(item.get("size"), int) or item["size"] <= 0 or source.stat().st_size != item["size"] or digest(source).lower() != item["sha256"].lower():
            raise ValueError("artifact bytes do not match producer size/SHA256: " + name)
        staged[name] = source
        # Strip public mirrors, layout URLs and any producer relocation fields.
        return {k: item[k] for k in ("version", "version_code", "size", "sha256") if k in item} | {"url": base_url + "artifacts/" + quote(name, safe=""), "mirrors": []}

    # QA policy pins the entry URL and rejects relocation to a different filename.
    # Empty relocation lets both byte-identical local aliases use that same policy.
    android = {"schema": 1, "qa_pending": True, "manifest_url": "" if layout == "portal" else base_url + names["android"], "manifest_mirrors": []}
    pc = {"qa_pending": True}
    if android_path:
        producer = json.loads(Path(android_path).read_text(encoding="utf-8-sig"))
        game = producer["game"]
        launcher = producer["launcher"]
        if game["version"] != "3.5.0" or game["package"] != "com.durango.offserver":
            raise ValueError("requires producer game 3.5.0, com.durango.offserver")
        if launcher["version"] != "2.0.0" or launcher["version_code"] != 12:
            raise ValueError("requires producer Android launcher 2.0.0/code12")
        if not game.get("builds") or any(abi not in ("arm64-v8a", "armeabi-v7a", "x86_64", "x86") or b["version_code"] != 30500 for abi, b in game["builds"].items()):
            raise ValueError("requires game code30500 and known ABI")
        # ReleaseParser.KNOWN_ABIS in launcher 2.0 reads only these ARM entries.
        if not {"arm64-v8a", "armeabi-v7a"}.intersection(game["builds"]):
            raise ValueError("requires at least one launcher-compatible ARM game build")
        android.update({"qa_pending": False, "game": {"package": game["package"], "version": game["version"], "min_sdk": game.get("min_sdk", 26), "builds": {abi: artifact(b) for abi, b in game["builds"].items()}}, "launcher": artifact(launcher), "min_launcher": 12, "servers_url": base_url + "servers.json", "history": []})
        if "tag" in game:
            android["game"]["tag"] = game["tag"]
    if pc_path:
        producer = json.loads(Path(pc_path).read_text(encoding="utf-8-sig"))
        if producer["version"] != "2.0.0":
            raise ValueError("requires producer PC launcher 2.0.0")
        pc = artifact(producer)
    # All validation precedes the first write; never leave a partial bundle on bad inputs.
    out.mkdir(parents=True)
    portal_dir = out / "portal" if layout == "portal" else out
    portal_dir.mkdir(exist_ok=True)
    for source in (ROOT / "portal").iterdir():
        if source.is_file():
            shutil.copy2(source, portal_dir / source.name)
    html = (portal_dir / "index.html").read_text(encoding="utf-8")
    html = html.replace("<head>", '<head>\n<meta id="qa-bundle" name="durango-channel" content="qa" data-layout="' + layout + '">')
    # A disabled QA link is safe even before JavaScript, or when scripts fail.
    html = re.sub(r'(id="dl-(?:pc|and)") href="[^"]*"', r'\1 aria-disabled="true"', html)
    html = re.sub(r'(<small id="dl-(?:pc|and)-v">)[^<]*', r'\1QA · รอไฟล์ทดสอบ', html)
    html = html.replace('<body>', '<body>\n<p role="status" style="text-align:center">QA · ชุดทดสอบภายใน · เกม 3.5 / รันเช่อ 2.0</p>')
    (portal_dir / "index.html").write_text(html, encoding="utf-8")
    if layout == "portal":
        (out / "index.html").write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url=portal/"><a href="portal/">QA portal</a>\n', encoding="utf-8")
    # Preserve the pinned catalog bytes that the game bakes, including line endings.
    shutil.copyfile(catalog_path, out / names["catalog"])
    for name, data in {"servers-v2.json": build_v2(catalog), "servers.json": build_v1(catalog), names["android"]: android, names["pc"]: pc}.items():
        write_json(out / name, data)
    # Some signed QA builds were pinned to the earlier local filenames. These
    # are byte-identical local aliases, never links or fallbacks to public main.
    aliases = {"servers-v3.json": names["catalog"], "android.json": names["android"], "pc-launcher.json": names["pc"]} if layout == "portal" else {}
    for alias, target in aliases.items():
        shutil.copyfile(out / target, out / alias)
    if staged:
        (out / "artifacts").mkdir()
        for name, source in staged.items():
            shutil.copy2(source, out / "artifacts" / name)
    report = {"channel": "qa", "layout": layout, "base_url": base_url, "portal_url": base_url + ("portal/" if layout == "portal" else ""), "local_aliases": aliases, "catalog_sha256": digest(out / names["catalog"]), "android_ready": not android.get("qa_pending", False), "pc_launcher_ready": not pc.get("qa_pending", False), "end_to_end_verified": False, "id_service_verified": False, "files": {p.relative_to(out).as_posix(): digest(p) for p in out.rglob("*") if p.is_file()}}
    write_json(out / "bundle.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8466/")
    parser.add_argument("--android", type=Path)
    parser.add_argument("--pc", type=Path)
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--layout", choices=("flat", "portal"), default="portal", help="portal matches the approved local QA origin; flat supports earlier previews")
    args = parser.parse_args()
    try:
        report = prepare(args.catalog, args.out, args.base_url, args.android, args.pc, args.artifacts, args.layout)
    except (ValueError, KeyError, OSError) as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "files"}, indent=2))


if __name__ == "__main__":
    main()
