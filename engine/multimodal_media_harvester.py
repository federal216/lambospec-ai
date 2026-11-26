#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
multimodal_media_harvester.py
Autonomous Multimodal (Image, Audio, Video) Intelligence Harvester for:
  - LamboSpec AI (Supercar Pre-Purchase & CCB/ECU Forensics)
  - CabinetScan AI (Clinical Pharmacovigilance, Supplement Clashes & Wearables)
  - ChronoSpec AI (Rolex & Luxury Horology Counterfeit & Acoustic Forensics)

Designed to run in C:\\orkestra (locally) and GitHub Actions (private repo: federal216/lambospec-ai)
with strict repository storage guards so GitHub file/repo limits are never violated.
"""

import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = Path(__file__).resolve().parent.parent
VAULT_DIR = BASE_DIR / "data" / "multimodal_vault"
THUMBS_DIR = VAULT_DIR / "thumbnails"
VAULT_DIR.mkdir(parents=True, exist_ok=True)
THUMBS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Federal216MultimodalVault/1.0 (https://github.com/federal216/lambospec-ai)"
}

# GitHub safety limits (keep private repo lean and fast)
MAX_THUMB_BYTES = 150 * 1024       # 150 KB per WebP thumbnail
MAX_THUMB_WIDTH = 640
MAX_THUMBS_PER_SYSTEM = 4
VAULT_SOFT_BUDGET_MB = 150.0       # Warn & skip binary caching above 150 MB
GITHUB_HARD_FILE_LIMIT_MB = 100.0  # GitHub hard reject limit per file
GITHUB_RECOMMENDED_REPO_MB = 1000.0

SYSTEM_TARGETS = {
    "lambospec": {
        "display_name": "LamboSpec AI",
        "image_queries": [
            "Lamborghini Huracan",
            "Lamborghini Aventador",
            "Carbon ceramic brake disc",
            "Lamborghini Urus",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "Lamborghini exhaust V10 V12 engine sound"},
            {"type": "podcast", "query": "Lamborghini exotic supercar buyer guide maintenance"},
        ],
        "video_queries": [
            "Lamborghini Huracan pre purchase inspection CCB brakes",
            "Lamborghini Aventador ISR clutch maintenance buyer guide",
        ],
        "commons_video_queries": [
            "Lamborghini",
        ],
    },
    "cabinetscan": {
        "display_name": "CabinetScan AI",
        "image_queries": [
            "Vitamin D3 supplement bottle",
            "Magnesium supplement capsules",
            "Continuous glucose monitor sensor",
            "Ashwagandha Withania somnifera",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "pharmacology medicine pronunciation"},
            {"type": "podcast", "query": "supplement interactions pharmacology longevity biomarkers"},
        ],
        "video_queries": [
            "supplement drug interactions CYP3A4 magnesium calcium absorption",
            "continuous glucose monitor sensor interference vitamin C",
        ],
        "commons_video_queries": [
            "pharmacology",
        ],
    },
    "chronospec": {
        "display_name": "ChronoSpec AI",
        "image_queries": [
            "Rolex Submariner",
            "Rolex Daytona",
            "Rolex watch movement caliber",
            "Rolex GMT-Master II",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "mechanical watch ticking escapement"},
            {"type": "podcast", "query": "Rolex authentication counterfeit watchmaker inspection"},
        ],
        "video_queries": [
            "how to spot fake Rolex Submariner 126610LN superclone calibre 3235",
            "Rolex timegrapher amplitude beat error watchmaker inspection",
        ],
        "commons_video_queries": [
            "mechanical watch movement",
        ],
    },
}


def http_get_json(url, timeout=15):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def query_wikimedia_media(search_query, filetype=None, limit=4):
    """Queries Wikimedia Commons API for images, audio, or video files."""
    q = f"{search_query} filetype:{filetype}" if filetype else search_query
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": q,
        "gsrnamespace": "6",
        "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": str(MAX_THUMB_WIDTH),
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    items = []
    try:
        data = http_get_json(url)
        pages = data.get("query", {}).get("pages", {})
        for pid, page in pages.items():
            infos = page.get("imageinfo", [])
            if not infos:
                continue
            ii = infos[0]
            ext = ii.get("extmetadata", {})
            lic = ext.get("LicenseShortName", {}).get("value", "Unknown")
            desc = ext.get("ImageDescription", {}).get("value", "")
            items.append({
                "source": "Wikimedia Commons",
                "title": page.get("title", "").replace("File:", ""),
                "url": ii.get("url"),
                "thumb_url": ii.get("thumburl"),
                "description_url": ii.get("descriptionurl"),
                "mime": ii.get("mime"),
                "size_bytes": ii.get("size"),
                "width": ii.get("width"),
                "height": ii.get("height"),
                "duration_sec": ii.get("duration"),
                "license": lic,
                "summary": desc[:240] if desc else "",
            })
    except Exception as e:
        print(f"    [!] Wikimedia query error ({q[:40]}): {e}")
    return items


def query_itunes_podcasts(search_query, limit=4):
    """Queries Apple Podcasts Search API for domain-relevant audio series & episodes."""
    params = urllib.parse.urlencode({
        "term": search_query,
        "media": "podcast",
        "entity": "podcastEpisode",
        "limit": str(limit),
    })
    url = f"https://itunes.apple.com/search?{params}"
    items = []
    try:
        data = http_get_json(url)
        for res in data.get("results", []):
            items.append({
                "source": "Apple Podcasts Directory",
                "title": res.get("trackName") or res.get("collectionName"),
                "show": res.get("collectionName"),
                "feed_url": res.get("feedUrl"),
                "episode_url": res.get("episodeUrl") or res.get("previewUrl"),
                "track_view_url": res.get("trackViewUrl"),
                "duration_ms": res.get("trackTimeMillis"),
                "release_date": res.get("releaseDate"),
            })
    except Exception as e:
        print(f"    [!] Podcast query error ({search_query[:40]}): {e}")
    return items


def query_ytdlp_videos(search_query, limit=3):
    """Uses yt-dlp metadata search (no heavy video download) to index video intelligence."""
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        return []
    cmd = [
        ytdlp,
        "--dump-single-json",
        "--flat-playlist",
        "--no-warnings",
        "--quiet",
        f"ytsearch{limit}:{search_query}",
    ]
    items = []
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        if res.returncode == 0 and res.stdout.strip():
            data = json.loads(res.stdout)
            for entry in data.get("entries", []):
                vid_id = entry.get("id")
                items.append({
                    "source": "YouTube (yt-dlp metadata)",
                    "title": entry.get("title"),
                    "url": entry.get("url") or (f"https://www.youtube.com/watch?v={vid_id}" if vid_id else None),
                    "channel": entry.get("channel") or entry.get("uploader"),
                    "duration_sec": entry.get("duration"),
                    "view_count": entry.get("view_count"),
                    "thumbnail": f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg" if vid_id else None,
                })
    except Exception as e:
        print(f"    [!] yt-dlp video search error ({search_query[:40]}): {e}")
    return items


def cache_webp_thumbnail(image_url, system_key, index_num):
    """Downloads image and stores a lightweight WebP thumbnail (<150 KB) for offline/GitHub preview."""
    if not HAS_PIL or not image_url:
        return None
    try:
        req = urllib.request.Request(image_url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read(8 * 1024 * 1024)  # Cap read at 8 MB
        img = Image.open(io.BytesIO(raw)).convert("RGB")
        if img.width > MAX_THUMB_WIDTH:
            new_h = int(img.height * (MAX_THUMB_WIDTH / img.width))
            img = img.resize((MAX_THUMB_WIDTH, max(1, new_h)), Image.Resampling.LANCZOS)

        sys_thumb_dir = THUMBS_DIR / system_key
        sys_thumb_dir.mkdir(parents=True, exist_ok=True)
        h_short = hashlib.sha256(image_url.encode("utf-8")).hexdigest()[:10]
        out_path = sys_thumb_dir / f"{system_key}_{index_num:02d}_{h_short}.webp"

        quality = 78
        while quality >= 40:
            buf = io.BytesIO()
            img.save(buf, format="WEBP", quality=quality, method=6)
            data = buf.getvalue()
            if len(data) <= MAX_THUMB_BYTES or quality == 40:
                out_path.write_bytes(data)
                return {
                    "local_path": str(out_path.relative_to(BASE_DIR)).replace("\\", "/"),
                    "bytes": len(data),
                    "sha256": hashlib.sha256(data).hexdigest(),
                }
            quality -= 12
    except Exception as e:
        print(f"    [!] Thumbnail cache skip ({image_url[:45]}): {e}")
    return None


def measure_repo_storage():
    """Calculates repository & vault sizes and checks GitHub limits."""
    total_bytes = 0
    vault_bytes = 0
    largest_files = []
    for p in BASE_DIR.rglob("*"):
        if not p.is_file():
            continue
        if ".git" in p.parts or "node_modules" in p.parts:
            continue
        sz = p.stat().st_size
        total_bytes += sz
        if VAULT_DIR in p.parents:
            vault_bytes += sz
        largest_files.append((sz, str(p.relative_to(BASE_DIR)).replace("\\", "/")))

    largest_files.sort(reverse=True)
    git_dir = BASE_DIR / ".git"
    git_bytes = sum(f.stat().st_size for f in git_dir.rglob("*") if f.is_file()) if git_dir.exists() else 0

    return {
        "working_tree_mb": round(total_bytes / (1024 * 1024), 2),
        "git_history_mb": round(git_bytes / (1024 * 1024), 2),
        "multimodal_vault_mb": round(vault_bytes / (1024 * 1024), 2),
        "vault_budget_mb": VAULT_SOFT_BUDGET_MB,
        "github_single_file_limit_mb": GITHUB_HARD_FILE_LIMIT_MB,
        "github_recommended_repo_limit_mb": GITHUB_RECOMMENDED_REPO_MB,
        "top_5_largest_files_mb": [
            {"path": path, "size_mb": round(sz / (1024 * 1024), 2)}
            for sz, path in largest_files[:5]
        ],
        "space_warning": (total_bytes + git_bytes) / (1024 * 1024) > 500.0,
    }


def harvest_system(sys_key, cfg, allow_thumb_download=True):
    print(f"\n[*] Harvesting Multimodal Intelligence for: {cfg['display_name']} ({sys_key})")
    images = []
    seen_img_urls = set()
    for q in cfg["image_queries"]:
        for item in query_wikimedia_media(q, filetype="bitmap", limit=3):
            u = item.get("url")
            if u and u not in seen_img_urls:
                seen_img_urls.add(u)
                images.append(item)
        time.sleep(0.4)

    if allow_thumb_download:
        cached = 0
        for item in images:
            if cached >= MAX_THUMBS_PER_SYSTEM:
                break
            mime = (item.get("mime") or "").lower()
            if mime in ("image/jpeg", "image/png", "image/webp"):
                dl_url = item.get("thumb_url") or item["url"]
                thumb_info = cache_webp_thumbnail(dl_url, sys_key, cached + 1)
                if thumb_info:
                    item["cached_thumbnail"] = thumb_info
                    cached += 1

    audio = []
    for aq in cfg["audio_queries"]:
        if aq["type"] == "commons_audio":
            audio.extend(query_wikimedia_media(aq["query"], filetype="audio", limit=4))
        elif aq["type"] == "podcast":
            audio.extend(query_itunes_podcasts(aq["query"], limit=4))
        time.sleep(0.4)

    videos = []
    for vq in cfg["video_queries"]:
        videos.extend(query_ytdlp_videos(vq, limit=3))
    for cvq in cfg.get("commons_video_queries", []):
        videos.extend(query_wikimedia_media(cvq, filetype="video", limit=3))

    payload = {
        "system": sys_key,
        "display_name": cfg["display_name"],
        "harvested_at_utc": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "images": len(images),
            "audio": len(audio),
            "videos": len(videos),
        },
        "images": images,
        "audio": audio,
        "videos": videos,
    }

    out_json = VAULT_DIR / f"{sys_key}_media_research.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"    [+] {cfg['display_name']}: {len(images)} images, {len(audio)} audio, {len(videos)} videos -> {out_json.name}")
    return payload


def write_summary_reports(results, storage):
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "# Multimodal Intelligence Vault (Image, Audio & Video Research)",
        "",
        f"> **Last Harvested:** `{now_str}`  ",
        "> **Scope:** LamboSpec AI, CabinetScan AI, ChronoSpec AI  ",
        "> **Private Repo Target:** `federal216/lambospec-ai`",
        "",
        "## 1. Harvested Media Summary",
        "",
        "| AI System | Images Indexed | Audio / Podcasts | Videos Indexed | Manifest File |",
        "|---|---:|---:|---:|---|",
    ]
    for k, r in results.items():
        c = r["counts"]
        lines.append(f"| **{r['display_name']}** | {c['images']} | {c['audio']} | {c['videos']} | `data/multimodal_vault/{k}_media_research.json` |")

    lines.extend([
        "",
        "## 2. GitHub Storage & Bandwidth Guard",
        "",
        f"- **Working Tree Size:** `{storage['working_tree_mb']} MB`",
        f"- **Git History (`.git`) Size:** `{storage['git_history_mb']} MB`",
        f"- **Multimodal Vault Size:** `{storage['multimodal_vault_mb']} MB` (Soft cap: `{storage['vault_budget_mb']} MB`)",
        f"- **GitHub Single-File Hard Limit:** `{storage['github_single_file_limit_mb']} MiB`",
        f"- **GitHub Recommended Repo Limit:** `{storage['github_recommended_repo_limit_mb']} MB` (1 GB)",
        f"- **Space Warning Triggered:** `{storage['space_warning']}`",
        "",
        "### Largest Tracked Assets",
    ])
    for item in storage["top_5_largest_files_mb"]:
        lines.append(f"- `{item['path']}` — `{item['size_mb']} MB`")

    lines.extend([
        "",
        "## 3. Architecture Note on Raw Audio/Video Binaries",
        "- Compact WebP thumbnails (`<= 150 KB`) and full image/audio/video metadata manifests are stored in Git.",
        "- Raw multi-megabyte `.mp4` / `.mp3` / `.wav` recordings are intentionally kept out of Git history (store heavy binaries in Cloudflare R2, GitHub Releases, or local `C:\\orkestra\\video_studio\\`) to avoid Git pack bloat.",
    ])

    (VAULT_DIR / "MULTIMODAL_VAULT_INDEX.md").write_text("\n".join(lines), encoding="utf-8")
    (VAULT_DIR / "storage_report.json").write_text(json.dumps(storage, indent=2), encoding="utf-8")


def main():
    print("=" * 75)
    print("  MULTIMODAL INTELLIGENCE HARVESTER (IMAGE + AUDIO + VIDEO)")
    print("  Targets: LamboSpec AI | CabinetScan AI | ChronoSpec AI")
    print("=" * 75)

    pre_storage = measure_repo_storage()
    allow_thumbs = pre_storage["multimodal_vault_mb"] < VAULT_SOFT_BUDGET_MB
    if not allow_thumbs:
        print(f"[!] Vault soft budget exceeded ({pre_storage['multimodal_vault_mb']} MB >= {VAULT_SOFT_BUDGET_MB} MB). Skipping thumbnail binary downloads; indexing metadata only.")

    results = {}
    for sys_key, cfg in SYSTEM_TARGETS.items():
        results[sys_key] = harvest_system(sys_key, cfg, allow_thumb_download=allow_thumbs)

    post_storage = measure_repo_storage()
    write_summary_reports(results, post_storage)

    print("\n" + "=" * 75)
    print(f"[✓] Complete! Working tree: {post_storage['working_tree_mb']} MB | .git: {post_storage['git_history_mb']} MB | Vault: {post_storage['multimodal_vault_mb']} MB")
    print("=" * 75)


if __name__ == "__main__":
    main()
