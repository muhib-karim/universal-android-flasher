#!/usr/bin/env python3
"""Fan out a Universal Android Flasher release to every store, feed and package channel CI can reach.

Tier 1 (zero-gate): GitHub Releases, GitHub Pages WebUSB PWA, Obtainium
config, and Komi Store discovery all publish from the tag push itself.

Tier 2 (auto-secret): F-Droid (GitLab MR) and IzzyOnDroid (Codeberg inclusion
issue) submit automatically on every release as soon as their repository
secret exists. Unconfigured channels are reported by secret name — never
skipped silently.

Tier 3 (manual): Google Play, Amazon Appstore, Samsung Galaxy Store and
Huawei AppGallery require vendor console onboarding and are reported as manual.
Morphe is a bytecode patcher (patch bundles only), not an APK store.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = "https://api.github.com"
GITLAB = "https://gitlab.com/api/v4"
CODEBERG = "https://codeberg.org/api/v1"
DEFAULT_REPO = "muhib-karim/universal-android-flasher"
APP_ID = "dev.muhibkarim.samsungotg.app"
HOMEPAGE = "https://muhib-karim.github.io/universal-android-flasher/"
FDROID_PATH = "metadata/dev.muhibkarim.samsungotg.app.yml"
STORES_FILE = Path("apps/web-flasher/public/stores.json")
OBTAINIUM_FILE = Path("apps/web-flasher/public/obtainium.json")
FDROID_RECIPE = Path("packaging/fdroid/dev.muhibkarim.samsungotg.app.yml")

SECRET_NAMES = ("FDROID_GITLAB_TOKEN", "CODEBERG_TOKEN")


class PublishError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class _RedirectHandler(urllib.request.HTTPRedirectHandler):
    """Strip Authorization when a redirect crosses hosts (e.g. GitHub -> Azure Blob)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is None:
            return None
        old_host = urllib.parse.urlsplit(req.full_url).netloc
        new_host = urllib.parse.urlsplit(newurl).netloc
        if old_host != new_host:
            for store in (new.headers, new.unredirected_hdrs):
                for key in [k for k in store if k.lower() == "authorization"]:
                    store.pop(key, None)
        return new


_OPENER = urllib.request.build_opener(_RedirectHandler())


def http_request(
    method: str,
    url: str,
    token: str | None = None,
    payload=None,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    auth_header: str | None = None,
    timeout: int = 60,
) -> tuple[int, bytes]:
    req_headers = {"User-Agent": "universal-android-flasher-publish-stores"}
    if headers:
        req_headers.update(headers)
    if auth_header:
        req_headers["Authorization"] = auth_header
    elif token:
        req_headers.setdefault("Authorization", f"Bearer {token}")
    body = data
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        req_headers.setdefault("Content-Type", "application/json")
    req = urllib.request.Request(url, data=body, method=method, headers=req_headers)
    try:
        with _OPENER.open(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        snippet = e.read().decode("utf-8", "replace")[:500]
        raise PublishError(f"{method} {url} -> HTTP {e.code}: {snippet}", e.code) from None
    except urllib.error.URLError as e:
        raise PublishError(f"{method} {url} -> {e.reason}") from None


def http_json(method: str, url: str, **kw):
    _, body = http_request(method, url, **kw)
    return json.loads(body.decode("utf-8")) if body else {}


def normalize_tag(raw: str) -> str:
    tag = raw.strip()
    if not tag:
        raise PublishError("A release tag is required (--tag or GITHUB_REF_NAME).")
    return tag if tag.startswith("v") else f"v{tag}"


def version_from_tag(tag: str) -> str:
    return re.sub(r"^v", "", tag)


def load_stores(root: Path = ROOT) -> dict:
    return json.loads((root / STORES_FILE).read_text(encoding="utf-8"))


def load_obtainium(root: Path = ROOT) -> dict:
    return json.loads((root / OBTAINIUM_FILE).read_text(encoding="utf-8"))


def parse_checksums(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
        if m:
            out[Path(m.group(2)).name] = m.group(1).lower()
    return out


def required_assets(tag: str) -> tuple[str, str]:
    apk = f"universal-android-flasher-{tag}.apk"
    return apk, f"{apk}.sha256"


def check_obtainium_config(root: Path = ROOT, repo: str = DEFAULT_REPO) -> dict:
    cfg = load_obtainium(root)
    if cfg.get("id") != APP_ID:
        raise PublishError(f"obtainium.json id must be {APP_ID}, got {cfg.get('id')!r}")
    if repo.removeprefix("https://github.com/") not in str(cfg.get("url", "")):
        raise PublishError(f"obtainium.json url does not point at {repo}: {cfg.get('url')!r}")
    try:
        settings = json.loads(cfg.get("additionalSettings", "{}"))
    except json.JSONDecodeError as e:
        raise PublishError(f"obtainium.json additionalSettings is not valid JSON: {e}") from None
    if not settings.get("apkFilterRegEx"):
        raise PublishError("obtainium.json additionalSettings.apkFilterRegEx is required")
    return {"id": cfg["id"], "url": cfg["url"], "apkFilterRegEx": settings["apkFilterRegEx"]}


def verify_github_release(repo: str, tag: str, token: str | None, check_checksum: bool = True) -> dict:
    apk_name, sha_name = required_assets(tag)
    rel = http_json("GET", f"{API}/repos/{repo}/releases/tags/{tag}", token=token)
    by_name = {a["name"]: a for a in rel.get("assets", [])}
    missing = [n for n in (apk_name, sha_name) if n not in by_name]
    if missing:
        raise PublishError(f"GitHub release {tag} is missing required asset(s): {', '.join(missing)}")
    apk_asset, sha_asset = by_name[apk_name], by_name[sha_name]
    sha_text = _OPENER.open(
        urllib.request.Request(sha_asset["browser_download_url"], headers={"User-Agent": "uaf-publish-stores"}),
        timeout=60,
    ).read().decode("utf-8", "replace")
    checksums = parse_checksums(sha_text)
    expected = checksums.get(apk_name)
    if not expected:
        raise PublishError(f"{sha_name} does not contain a checksum for {apk_name}")
    result = {
        "verified": True,
        "apkName": apk_name,
        "apkSizeBytes": apk_asset.get("size"),
        "apkSha256": expected,
        "checksumVerified": False,
    }
    if check_checksum:
        apk_bytes = _OPENER.open(
            urllib.request.Request(apk_asset["browser_download_url"], headers={"User-Agent": "uaf-publish-stores"}),
            timeout=120,
        ).read()
        actual = hashlib.sha256(apk_bytes).hexdigest()
        if actual != expected:
            raise PublishError(f"APK SHA-256 mismatch for {apk_name}: expected {expected}, got {actual}")
        result["checksumVerified"] = True
    return result


def _gitlab_mr(token: str, tag: str, version: str, recipe_text: str) -> dict:
    headers = {"PRIVATE-TOKEN": token}
    project = http_json(
        "GET",
        f"{GITLAB}/projects/{urllib.parse.quote('fdroid/fdroiddata', safe='')}",
        headers=headers,
    )
    project_id = project["id"]
    target_branch = project.get("default_branch") or "master"
    source_branch = f"uaf-release-{version}"

    existing = http_json(
        "GET",
        f"{GITLAB}/projects/{project_id}/merge_requests?state=opened&source_branch="
        + urllib.parse.quote(source_branch, safe=""),
        headers=headers,
    )
    if existing:
        return {"status": "existing", "url": existing[0].get("web_url"), "branch": source_branch}

    try:
        http_json(
            "POST",
            f"{GITLAB}/projects/{project_id}/repository/branches",
            headers=headers,
            payload={"branch": source_branch, "ref": target_branch},
        )
    except PublishError as e:
        if e.status != 400 and "already exists" not in str(e):
            raise

    file_api = f"{GITLAB}/projects/{project_id}/repository/files/{urllib.parse.quote(FDROID_PATH, safe='')}"
    file_payload = {
        "branch": source_branch,
        "content": recipe_text,
        "commit_message": f"Add Universal Android Flasher {version} ({tag}) metadata",
    }
    try:
        http_request("GET", f"{file_api}?ref={urllib.parse.quote(source_branch, safe='')}", headers=headers)
        method = "PUT"
    except PublishError as e:
        if e.status != 404:
            raise
        method = "POST"
    http_request(method, file_api, headers=headers, payload=file_payload)

    mr = http_json(
        "POST",
        f"{GITLAB}/projects/{project_id}/merge_requests",
        headers=headers,
        payload={
            "source_branch": source_branch,
            "target_branch": target_branch,
            "title": f"Add Universal Android Flasher {version} ({tag})",
            "description": (
                "Adds F-Droid metadata for Universal Android Flasher "
                f"({APP_ID}, {tag}) from {DEFAULT_REPO}.\n\n"
                "Recipe source: packaging/fdroid/dev.muhibkarim.samsungotg.app.yml\n"
                "Release: https://github.com/muhib-karim/universal-android-flasher/releases/tag/" + tag
            ),
        },
    )
    return {"status": "submitted", "url": mr.get("web_url"), "branch": source_branch}


def fdroid_recipe_for_release(tag: str, version: str, root: Path = ROOT) -> str:
    recipe = (root / FDROID_RECIPE).read_text(encoding="utf-8")
    gradle = (root / "android/app/build.gradle.kts").read_text(encoding="utf-8")
    match = re.search(r"versionCode\s*=\s*(\d+)", gradle)
    if not match:
        raise PublishError("Could not read versionCode from android/app/build.gradle.kts")
    code = int(match.group(1))
    recipe = re.sub(r"versionName: .*", f"versionName: {version}", recipe)
    recipe = re.sub(r"versionCode: \d+", f"versionCode: {code}", recipe)
    recipe = re.sub(r"commit: .*", f"commit: {tag}", recipe)
    recipe = re.sub(r"CurrentVersion: .*", f"CurrentVersion: {version}", recipe)
    recipe = re.sub(r"CurrentVersionCode: \d+", f"CurrentVersionCode: {code}", recipe)
    return recipe


def submit_fdroid(token: str, tag: str, version: str, root: Path = ROOT) -> dict:
    recipe = fdroid_recipe_for_release(tag, version, root)
    return _gitlab_mr(token, tag, version, recipe)


def _izzy_issue_body(tag: str, repo: str) -> str:
    return (
        f"App: Universal Android Flasher ({APP_ID})\n"
        f"Source: https://github.com/{repo}\n"
        f"Releases: https://github.com/{repo}/releases/tag/{tag}\n"
        f"APK asset: universal-android-flasher-{tag}.apk\n"
        "F-Droid recipe and fastlane metadata are included in the repository. "
        "The release workflow already publishes signed APKs, SHA-256 sidecars, and Obtainium config on every tag."
    )


def submit_izzyondroid(token: str, tag: str, repo: str) -> dict:
    auth = f"token {token}"
    issues = http_json(
        "GET",
        f"{CODEBERG}/repos/IzzyOnDroid/repodata/issues?state=open&type=issues&limit=50",
        auth_header=auth,
    )
    for issue in issues if isinstance(issues, list) else []:
        text = f"{issue.get('title', '')} {issue.get('body', '')}"
        if APP_ID in text or f"universal-android-flasher" in text.lower():
            return {"status": "existing", "url": issue.get("html_url")}
    issue = http_json(
        "POST",
        f"{CODEBERG}/repos/IzzyOnDroid/repodata/issues",
        auth_header=auth,
        payload={
            "title": f"[AppRequest] Universal Android Flasher ({APP_ID})",
            "body": _izzy_issue_body(tag, repo),
        },
    )
    return {"status": "submitted", "url": issue.get("html_url")}


def build_report(
    tag: str,
    version: str,
    repo: str,
    stores: dict,
    obtainium_check: dict,
    release_check: dict | None,
    dry_run: bool,
    env: dict[str, str] | None = None,
    root: Path = ROOT,
) -> dict:
    env = dict(os.environ) if env is None else env
    channels = []
    for store in stores.get("stores", []):
        entry = {k: store.get(k) for k in ("id", "name", "platforms", "tier", "mode", "url", "secret") if store.get(k) is not None}
        note = store.get("note", "")
        tier = store.get("tier")
        if tier == "zero-gate":
            entry["status"] = "live"
            entry["action"] = "published/dry-run" if dry_run else "published"
        elif tier == "auto-secret":
            secret = store.get("secret")
            token = env.get(secret, "") if secret else ""
            if dry_run:
                entry["status"] = "would-submit" if token else "auto-on-secret"
                entry["action"] = f"secret {secret} present" if token else f"waiting for {secret}"
            elif not token:
                entry["status"] = "unconfigured"
                entry["action"] = f"set {secret} to auto-submit"
            else:
                try:
                    if store["id"] == "fdroid":
                        result = submit_fdroid(token, tag, version, root)
                    elif store["id"] == "izzyondroid":
                        result = submit_izzyondroid(token, tag, repo)
                    else:
                        result = {"status": "unconfigured", "action": f"no adapter for {store['id']}"}
                except PublishError as e:
                    raise PublishError(f"{store['name']} auto-submit failed: {e}", status=e.status) from None
                entry["status"] = result.get("status", "submitted")
                entry["action"] = result.get("url") or "submitted"
        if tier == "manual":
            entry["status"] = "manual"
            entry["action"] = "vendor console onboarding"
        if note:
            entry["note"] = note
        channels.append(entry)

    return {
        "schema": 1,
        "appId": APP_ID,
        "repo": repo,
        "tag": tag,
        "version": version,
        "homepage": HOMEPAGE,
        "generatedAt": datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z"),
        "dryRun": dry_run,
        "obtainium": obtainium_check,
        "release": release_check,
        "channels": channels,
        "notApplicable": {
            "morphe": "Morphe is an Android bytecode patcher for YouTube/Reddit and only distributes patch bundles (.mpp) via Morphe Manager sources, not standalone APKs.",
        },
    }


def render_summary(report: dict) -> str:
    lines = [
        "## Universal Android Flasher — Store Distribution Report",
        "",
        f"- **Tag:** `{report['tag']}` · **Version:** `{report['version']}` · **Repo:** `{report['repo']}`",
        f"- **Generated:** `{report['generatedAt']}` · **Dry run:** `{str(report['dryRun']).lower()}`",
    ]
    rel = report.get("release")
    if rel:
        lines.append(
            f"- **Release assets:** `{rel.get('apkName')}` ({rel.get('apkSizeBytes')} bytes), "
            f"SHA-256 `{rel.get('apkSha256')}`, checksum verified: `{rel.get('checksumVerified')}`"
        )
    else:
        lines.append("- **Release assets:** not checked (dry-run / verification disabled)")
    lines += ["", "| Channel | Platforms | Tier | Status | Action |", "| --- | --- | --- | --- | --- |"]
    for ch in report["channels"]:
        lines.append(
            f"| [{ch['name']}]({ch.get('url') or HOMEPAGE}) | {ch.get('platforms') or ''} | "
            f"{ch.get('tier')} | `{ch.get('status')}` | {ch.get('action') or ''} |"
        )
    lines += [
        "",
        "**Morphe note:** " + report["notApplicable"]["morphe"],
        "",
        "Rule: every `v*` tag push must finish with `publish-stores` green. Unconfigured secrets are reported here, never skipped silently.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Publish Universal Android Flasher releases to every store/channel.")
    parser.add_argument("--tag", default=os.environ.get("GITHUB_REF_NAME", ""), help="Release tag (e.g. v2.2.2)")
    parser.add_argument("--version", default="", help="Version without v (derived from --tag when omitted)")
    parser.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY", DEFAULT_REPO))
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN", ""))
    parser.add_argument("--dry-run", action="store_true", help="Do not call upstream write APIs")
    parser.add_argument("--verify-release", action="store_true", help="Verify GitHub release assets & checksum")
    parser.add_argument("--summary", default="", help="Append Markdown summary to this path (e.g. GITHUB_STEP_SUMMARY)")
    parser.add_argument("--report", default=str(ROOT / "distribution-report.json"))
    args = parser.parse_args(argv)

    if os.environ.get("GITHUB_REPOSITORY") and args.repo == DEFAULT_REPO:
        args.repo = os.environ["GITHUB_REPOSITORY"]

    try:
        tag = normalize_tag(args.tag)
        version = args.version or version_from_tag(tag)
        stores = load_stores()
        obtainium_check = check_obtainium_config()
        release_check = None
        if args.verify_release and not args.dry_run:
            release_check = verify_github_release(args.repo, tag, args.token or None, check_checksum=True)
        report = build_report(tag, version, args.repo, stores, obtainium_check, release_check, args.dry_run)
        Path(args.report).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        summary = render_summary(report)
        if args.summary:
            with open(args.summary, "a", encoding="utf-8") as fh:
                fh.write(summary + "\n")
        print(summary)
        return 0
    except PublishError as e:
        print(f"publish_stores error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
