#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""publish.py —— 发一版 YouGuest：Release + APK + 回写更新配置，全走 GitHub API。

为什么要脚本：手发版本时最容易漏两件事——传了 APK 忘了改 config（用户永远收不到提示），
或者改了 config 但 sha256 对不上（用户下到的包校验不过）。这里一次做完，且配置里的
size / sha256 都是从 APK 本体算出来的，不靠手填。

用法：
    GH_TOKEN=xxx python3 tools/publish.py \
        --version-name 0.0.4 --version-code 159 \
        --apk ../YouGuest-0.0.4-vc159-arm64.apk \
        --notes-file CHANGELOG.md \
        [--repo LinLin850318/youguest-release] [--config config/ort-ui.json] [--draft]
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import urllib.request
import urllib.error

API = "https://api.github.com"
UPLOAD = "https://uploads.github.com"


def req(method, url, token, data=None, headers=None, raw=False):
    h = {
        "Authorization": "token " + token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "youguest-publish",
    }
    if headers:
        h.update(headers)
    body = data
    if data is not None and not isinstance(data, (bytes, bytearray)):
        body = json.dumps(data).encode()
    r = urllib.request.Request(url, data=body, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=180) as resp:
            payload = resp.read()
            return resp.status, (payload if raw else json.loads(payload or b"{}"))
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        raise SystemExit(f"{method} {url} -> HTTP {e.code}: {detail[:400]}")


def sha256_of(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def get_config(token, repo, path):
    url = f"{API}/repos/{repo}/contents/{path}"
    status, d = req("GET", url, token)
    if status != 200:
        raise SystemExit(f"读不到配置 {path}")
    text = base64.b64decode(d["content"]).decode()
    return json.loads(text), d["sha"]


def put_config(token, repo, path, cfg, sha, message):
    url = f"{API}/repos/{repo}/contents/{path}"
    content = base64.b64encode(
        (json.dumps(cfg, ensure_ascii=False, indent=2) + "\n").encode()
    ).decode()
    body = {"message": message, "content": content}
    if sha:
        body["sha"] = sha
    status, _ = req("PUT", url, token, body)
    return status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version-name", required=True)
    ap.add_argument("--version-code", type=int, required=True)
    ap.add_argument("--apk", required=True)
    ap.add_argument("--notes-file", default="")
    ap.add_argument("--notes", default="")
    ap.add_argument("--repo", default="LinLin850318/youguest-release")
    ap.add_argument("--config", default="config/ort-ui.json")
    ap.add_argument("--tag", default="")
    ap.add_argument("--draft", action="store_true")
    args = ap.parse_args()

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("缺 GH_TOKEN")
    if not os.path.isfile(args.apk):
        raise SystemExit(f"找不到 APK：{args.apk}")

    tag = args.tag or f"v{args.version_name}"
    size = os.path.getsize(args.apk)
    digest = sha256_of(args.apk)
    apk_name = os.path.basename(args.apk)

    notes = args.notes
    if args.notes_file and os.path.isfile(args.notes_file):
        notes = open(args.notes_file, encoding="utf-8").read()

    # 1) Release
    status, rel = req(
        "POST",
        f"{API}/repos/{args.repo}/releases",
        token,
        {
            "tag_name": tag,
            "name": f"YouGuest {args.version_name}（vc{args.version_code}）",
            "body": notes or f"YouGuest {args.version_name}",
            "draft": bool(args.draft),
            "prerelease": False,
        },
    )
    release_id = rel["id"]

    # 2) 传 APK
    data = open(args.apk, "rb").read()
    status, asset = req(
        "POST",
        f"{UPLOAD}/repos/{args.repo}/releases/{release_id}/assets?name={apk_name}",
        token,
        data,
        {"Content-Type": "application/vnd.android.package-archive"},
    )
    asset_url = asset["browser_download_url"]
    print(f"asset: {asset_url} ({asset['size']} bytes, {asset['state']})")

    # 3) 回写配置
    cfg, sha = get_config(token, args.repo, args.config)
    gh_link = {"name": "GitHub 直连", "url": asset_url}
    links = [l for l in cfg.get("downloadLinks", []) if l.get("name") != gh_link["name"]]
    links.insert(0, gh_link)
    cfg.update(
        {
            "versionName": args.version_name,
            "versionCode": args.version_code,
            "latestVersion": args.version_name,
            "title": f"YouGuest {args.version_name}",
            "changelog": notes or cfg.get("changelog", ""),
            "releaseNotes": f"{args.version_name}：见 changelog",
            "size": size,
            "sha256": digest,
            "downloadUrl": asset_url,
            "apkUrl": asset_url,
            "url": asset_url,
            "downloadLinks": links,
            "releasePage": f"https://github.com/{args.repo}/releases/tag/{tag}",
        }
    )
    put_config(token, args.repo, args.config, cfg,
               sha, f"release: {args.version_name} (vc{args.version_code})")
    print(f"config updated: {args.version_name} vc{args.version_code} sha256={digest[:16]}…")


if __name__ == "__main__":
    main()
