#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
multimodal_media_harvester.py
Autonomous Multimodal Text-Only Synthesis Engine (Image/Video/Audio -> Detailed Written Descriptions + Takeaways):
  - LamboSpec AI (Supercar Pre-Purchase & CCB/ECU Forensics)
  - CabinetScan AI (Clinical Pharmacovigilance, Supplement Clashes & Wearables)
  - ChronoSpec AI (Rolex & Luxury Horology Counterfeit & Acoustic Forensics)

Strict Zero-Binary Storage Rules (Directive 2026-12-01):
  1. ZERO MEDIA ARCHIVING: Never keep downloaded images, audio, or video files on GitHub or laptop.
  2. DETAILED WRITTEN SYNTHESIS: Every inspected image or long-form video/podcast is converted into
     exhaustive written visual/technical descriptions (`descriptions/*.md`) and full transcripts/notes
     (`transcripts/*.md`), plus actionable structured insights in `pdf_improvement_insights.{md,json}`.
  3. INSTANT CLEANUP: Any temporary media inspected via Vision/Whisper is deleted immediately.
"""

import hashlib
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

try:
    from PIL import Image, ImageFile
    ImageFile.LOAD_TRUNCATED_IMAGES = True
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = Path(__file__).resolve().parent.parent
VAULT_DIR = BASE_DIR / "data" / "multimodal_vault"
THUMBS_DIR = VAULT_DIR / "thumbnails"
TRANSCRIPTS_DIR = VAULT_DIR / "transcripts"
DESCRIPTIONS_DIR = VAULT_DIR / "descriptions"
for d in (VAULT_DIR, THUMBS_DIR, TRANSCRIPTS_DIR, DESCRIPTIONS_DIR):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": "Federal216MultimodalVault/4.0 (https://github.com/federal216/lambospec-ai)"
}

# Strict text-only policy: zero image/video/audio binary files archived
ALLOW_MEDIA_ARCHIVING = False
MAX_IMAGE_WIDTH = 800
MAX_IMAGE_BYTES = 0
MAX_IMAGES_PER_SYSTEM = 0
THUMB_VAULT_MAX_MB = 0.0
REPO_IMAGE_CUTOFF_MB = 0.0
GITHUB_HARD_FILE_LIMIT_MB = 100.0

SYSTEM_TARGETS = {
    "lambospec": {
        "display_name": "LamboSpec AI",
        "vision_focus": "Lamborghini model, exterior/brake rotor/engine bay condition, visible aero or options",
        "image_queries": [
            "Lamborghini Huracan",
            "Lamborghini Aventador",
            "Carbon ceramic brake disc",
            "Lamborghini Urus",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "Lamborghini engine sound"},
            {"type": "podcast", "query": "Lamborghini exotic supercar buyer guide maintenance"},
            {"type": "yt_av", "query": "Lamborghini Huracan V10 exhaust cold start sound inspection"},
        ],
        "video_queries": [
            "Lamborghini Huracan pre purchase inspection CCB brakes",
            "Lamborghini Aventador ISR clutch maintenance buyer guide",
        ],
        "commons_video_queries": [
            "Lamborghini Huracan",
            "Lamborghini Aventador",
        ],
    },
    "cabinetscan": {
        "display_name": "CabinetScan AI",
        "vision_focus": "supplement or medication bottle/device details, active ingredients, dosage labels, and packaging",
        "image_queries": [
            "Vitamin D3 supplement bottle",
            "Magnesium supplement capsules",
            "Continuous glucose monitor sensor",
            "Ashwagandha Withania somnifera",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "pharmacology pronunciation"},
            {"type": "podcast", "query": "supplement interactions pharmacology longevity biomarkers"},
            {"type": "yt_av", "query": "magnesium calcium absorption vitamin D3 K2 pharmacology"},
        ],
        "video_queries": [
            "Calcium and Magnesium Absorption Basics",
            "How Medications Get Absorbed By Your Body",
        ],
        "commons_video_queries": [
            "Endocytosis Pharmacology",
        ],
    },
    "chronospec": {
        "display_name": "ChronoSpec AI",
        "vision_focus": "Rolex reference, dial typography, bezel markings, cyclops, case/pushers, and movement caliber details",
        "image_queries": [
            "Rolex Submariner",
            "Rolex Daytona",
            "Rolex watch movement caliber",
            "Rolex GMT-Master II",
        ],
        "audio_queries": [
            {"type": "commons_audio", "query": "mechanical watch ticking"},
            {"type": "podcast", "query": "Rolex authentication counterfeit watchmaker inspection"},
            {"type": "yt_av", "query": "Rolex Calibre 3235 mechanical watch ticking sound 28800"},
        ],
        "video_queries": [
            "how to spot fake Rolex Submariner 126610LN superclone",
            "Rolex timegrapher watchmaker inspection",
        ],
        "commons_video_queries": [
            "watch escapement tourbillon",
        ],
    },
}


def clean_html(raw_text: str) -> str:
    if not raw_text:
        return ""
    txt = re.sub(r"<[^>]+>", " ", raw_text)
    txt = html.unescape(txt)
    return re.sub(r"\s+", " ", txt).strip()


def http_get_bytes(url: str, timeout: int = 20, max_bytes: int = 12 * 1024 * 1024) -> bytes:
    req = urllib.request.Request(url, headers=HEADERS)
    buf = bytearray()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            buf.extend(chunk)
            if len(buf) > max_bytes:
                raise ValueError(f"Download exceeded safety cap ({max_bytes} bytes)")
    return bytes(buf)


def http_get_json(url: str, timeout: int = 15):
    return json.loads(http_get_bytes(url, timeout=timeout).decode("utf-8", errors="replace"))


def query_wikimedia_media(search_query: str, filetype=None, limit: int = 4):
    q = f"{search_query} filetype:{filetype}" if filetype else search_query
    params = urllib.parse.urlencode({
        "action": "query",
        "generator": "search",
        "gsrsearch": q,
        "gsrnamespace": "6",
        "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": str(MAX_IMAGE_WIDTH),
        "format": "json",
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    items = []
    try:
        data = http_get_json(url)
        pages = data.get("query", {}).get("pages", {})
        for _, page in pages.items():
            infos = page.get("imageinfo", [])
            if not infos:
                continue
            ii = infos[0]
            ext = ii.get("extmetadata", {})
            lic = clean_html(ext.get("LicenseShortName", {}).get("value", "Unknown"))
            desc = clean_html(ext.get("ImageDescription", {}).get("value", ""))
            items.append({
                "source": "Wikimedia Commons",
                "title": page.get("title", "").replace("File:", ""),
                "url": ii.get("url"),
                "thumb_url": ii.get("thumburl"),
                "description_url": ii.get("descriptionurl"),
                "mime": ii.get("mime"),
                "original_size_bytes": ii.get("size"),
                "width": ii.get("width"),
                "height": ii.get("height"),
                "duration_sec": ii.get("duration"),
                "license": lic,
                "summary": desc[:400],
            })
    except Exception as e:
        print(f"    [!] Wikimedia query error ({q[:40]}): {e}")
    return items


def describe_image_text(img_path: Path, item: dict, focus: str) -> str:
    """Produces a detailed written visual breakdown & PDF-ready engineering takeaway (via Orkestra Vision AI if available)."""
    analyzer = Path(r"C:\orkestra\vision_audio_analyzer.py")
    if analyzer.exists() and img_path and img_path.exists():
        prompt = (
            f"Provide a thorough written forensic description of every relevant detail in this reference image "
            f"(domain focus: {focus}) and list concrete verification takeaways useful for an audit PDF."
        )
        try:
            res = subprocess.run(
                [sys.executable, str(analyzer), str(img_path), "--prompt", prompt, "--delete-after"],
                capture_output=True, text=True, timeout=45, encoding="utf-8", errors="replace"
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass
    parts = [f"Title: {item.get('title', 'Unknown')}"]
    if item.get("summary"):
        parts.append(f"Visual Context: {item['summary']}")
    if item.get("width") and item.get("height"):
        parts.append(f"Source Dimensions: {item['width']}x{item['height']} ({item.get('mime', 'image')})")
    if item.get("license"):
        parts.append(f"Attribution: {item['license']}")
    return " | ".join(parts)


def process_image_with_quota(item: dict, sys_key: str, index_num: int, focus: str, allow_binary: bool):
    """
    Zero-archive mode: fetches image only into an ephemeral temp folder if vision analysis is available,
    generates a detailed written description, and immediately deletes the temporary image binary.
    """
    dl_url = item.get("thumb_url") or item.get("url")
    if not dl_url:
        return None, describe_image_text(None, item, focus)

    if Path(r"C:\orkestra\vision_audio_analyzer.py").exists():
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_img = Path(tmpdir) / "inspect.jpg"
                tmp_img.write_bytes(http_get_bytes(dl_url, timeout=15, max_bytes=4 * 1024 * 1024))
                desc = describe_image_text(tmp_img, item, focus)
                tmp_img.unlink(missing_ok=True)
                return None, desc
        except Exception:
            pass

    return None, describe_image_text(None, item, focus)


def query_itunes_podcasts_with_notes(search_query: str, limit: int = 3):
    params = urllib.parse.urlencode({
        "term": search_query,
        "media": "podcast",
        "entity": "podcastEpisode",
        "limit": str(limit),
    })
    url = f"https://itunes.apple.com/search?{params}"
    items = []
    feed_cache = {}
    try:
        data = http_get_json(url)
        for res in data.get("results", []):
            title = res.get("trackName") or res.get("collectionName") or ""
            feed_url = res.get("feedUrl")
            notes = clean_html(res.get("description") or res.get("shortDescription") or "")

            if not notes and feed_url:
                try:
                    if feed_url not in feed_cache:
                        feed_cache[feed_url] = http_get_bytes(feed_url, timeout=15, max_bytes=3 * 1024 * 1024)
                    root = ET.fromstring(feed_cache[feed_url])
                    for ep in root.findall(".//item"):
                        ep_title = (ep.findtext("title") or "").strip()
                        if ep_title and (ep_title.lower() == title.lower() or title.lower()[:25] in ep_title.lower()):
                            notes = clean_html(ep.findtext("description") or "")[:1500]
                            break
                except Exception:
                    pass

            items.append({
                "source": "Apple Podcasts (Text Notes Extracted)",
                "title": title,
                "show": res.get("collectionName"),
                "track_view_url": res.get("trackViewUrl"),
                "duration_ms": res.get("trackTimeMillis"),
                "release_date": res.get("releaseDate"),
                "transcript_or_notes": notes[:1500],
            })
    except Exception as e:
        print(f"    [!] Podcast query error ({search_query[:40]}): {e}")
    return items


def parse_vtt_to_text(vtt_content: str, max_chars: int = 8000) -> str:
    lines_out = []
    seen_recent = []
    for raw_line in vtt_content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
            continue
        if "-->" in line or re.match(r"^\d+$", line):
            continue
        line = re.sub(r"<[^>]+>", "", line)
        line = html.unescape(line).strip()
        if not line or line in seen_recent:
            continue
        seen_recent.append(line)
        if len(seen_recent) > 4:
            seen_recent.pop(0)
        lines_out.append(line)
    full = re.sub(r"\s+", " ", " ".join(lines_out)).strip()
    return full[:max_chars]


def query_and_transcribe_yt(search_query: str, limit: int = 3, is_audio_focus: bool = False):
    ytdlp = shutil.which("yt-dlp")
    if not ytdlp:
        return []

    js_args = ["--js-runtimes", "node"] if shutil.which("node") else []
    cmd = [
        ytdlp, *js_args,
        "--dump-single-json", "--flat-playlist", "--no-warnings", "--quiet",
        f"ytsearch{limit}:{search_query}",
    ]
    items = []
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30, encoding="utf-8", errors="replace")
        if res.returncode != 0 or not res.stdout.strip():
            return []
        data = json.loads(res.stdout)
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            for entry in data.get("entries", []):
                vid_id = entry.get("id")
                if not vid_id:
                    continue
                vid_url = entry.get("url") or f"https://www.youtube.com/watch?v={vid_id}"
                transcript_text = ""

                sub_cmd = [
                    ytdlp, *js_args,
                    "--write-auto-sub", "--write-sub", "--sub-langs", "en.*,en",
                    "--skip-download", "--sub-format", "vtt", "--no-warnings", "--quiet",
                    "-o", str(tmp_path / f"{vid_id}.%(ext)s"), vid_url,
                ]
                try:
                    subprocess.run(sub_cmd, capture_output=True, text=True, timeout=25)
                    vtt_files = sorted(tmp_path.glob(f"{vid_id}*.vtt"))
                    if vtt_files:
                        transcript_text = parse_vtt_to_text(
                            vtt_files[0].read_text(encoding="utf-8", errors="replace")
                        )
                        for vf in vtt_files:
                            vf.unlink(missing_ok=True)
                except Exception:
                    pass

                for leftover in tmp_path.glob(f"{vid_id}*"):
                    leftover.unlink(missing_ok=True)

                items.append({
                    "source": "YouTube (Transcript Extracted, Video Deleted/Skipped)",
                    "media_kind": "audio" if is_audio_focus else "video",
                    "id": vid_id,
                    "title": entry.get("title"),
                    "url": vid_url,
                    "channel": entry.get("channel") or entry.get("uploader"),
                    "duration_sec": entry.get("duration"),
                    "view_count": entry.get("view_count"),
                    "thumbnail": f"https://i.ytimg.com/vi/{vid_id}/hqdefault.jpg",
                    "transcript_chars": len(transcript_text),
                    "transcript_text": transcript_text,
                })
    except Exception as e:
        print(f"    [!] yt-dlp transcript search error ({search_query[:40]}): {e}")
    return items


def measure_repo_storage():
    total_bytes = 0
    vault_bytes = 0
    thumbs_bytes = 0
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
        if THUMBS_DIR in p.parents:
            thumbs_bytes += sz
        largest_files.append((sz, str(p.relative_to(BASE_DIR)).replace("\\", "/")))

    largest_files.sort(reverse=True)
    git_dir = BASE_DIR / ".git"
    git_bytes = sum(f.stat().st_size for f in git_dir.rglob("*") if f.is_file()) if git_dir.exists() else 0

    working_mb = round(total_bytes / (1024 * 1024), 2)
    thumbs_mb = round(thumbs_bytes / (1024 * 1024), 2)
    image_quota_reached = (working_mb >= REPO_IMAGE_CUTOFF_MB) or (thumbs_mb >= THUMB_VAULT_MAX_MB)

    return {
        "working_tree_mb": working_mb,
        "git_history_mb": round(git_bytes / (1024 * 1024), 2),
        "multimodal_vault_mb": round(vault_bytes / (1024 * 1024), 2),
        "thumbnails_mb": thumbs_mb,
        "thumbnail_quota_mb": THUMB_VAULT_MAX_MB,
        "repo_image_cutoff_mb": REPO_IMAGE_CUTOFF_MB,
        "image_quota_reached_text_only": image_quota_reached,
        "max_image_kb": MAX_IMAGE_BYTES // 1024,
        "github_hard_file_limit_mb": GITHUB_HARD_FILE_LIMIT_MB,
        "top_10_largest_files_mb": [
            {"path": path, "size_mb": round(sz / (1024 * 1024), 2)}
            for sz, path in largest_files[:10]
        ],
        "space_warning": image_quota_reached,
    }


def harvest_system(sys_key: str, cfg: dict, allow_image_binaries: bool = False):
    print(f"\n[*] Harvesting {cfg['display_name']} ({sys_key}) | Storage Policy: TEXT-ONLY SYNTHESIS (0 Media Binaries)")

    # 1. IMAGES -> Exhaustive written descriptions only (temporary binary deleted immediately)
    images = []
    seen_img = set()
    for q in cfg["image_queries"]:
        for item in query_wikimedia_media(q, filetype="bitmap", limit=3):
            u = item.get("url")
            if u and u not in seen_img:
                seen_img.add(u)
                images.append(item)
        time.sleep(0.3)

    shrunk_count = 0
    desc_lines = [
        f"# {cfg['display_name']} — Visual Reference Text Descriptions",
        "",
        f"> **Harvested (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}`  ",
        "> **Binary Image Storage Mode:** `Text-Only Synthesis (Zero Archived Media Policy)`",
        "",
    ]

    for idx, item in enumerate(images, 1):
        saved_info, text_desc = process_image_with_quota(
            item, sys_key, idx, cfg["vision_focus"], allow_binary=False
        )
        item["text_description"] = text_desc
        if saved_info:
            item["shrunk_webp"] = saved_info
            shrunk_count += 1

        desc_lines.append(f"## {idx}. {item.get('title', 'Untitled Image')}")
        desc_lines.append(f"- **URL:** {item.get('url')}")
        if saved_info:
            desc_lines.append(f"- **Local Shrunk WebP:** `{saved_info['local_path']}` ({round(saved_info['bytes']/1024, 1)} KB)")
        else:
            desc_lines.append("- **Binary Stored:** No (Text-only description kept)")
        desc_lines.append(f"- **Visual Description:** {text_desc}")
        desc_lines.append("")

    (DESCRIPTIONS_DIR / f"{sys_key}_images_descriptions.md").write_text("\n".join(desc_lines), encoding="utf-8")

    # 2. AUDIO -> Transcripts & Notes
    audio = []
    for aq in cfg["audio_queries"]:
        if aq["type"] == "commons_audio":
            audio.extend(query_wikimedia_media(aq["query"], filetype="audio", limit=3))
        elif aq["type"] == "podcast":
            audio.extend(query_itunes_podcasts_with_notes(aq["query"], limit=3))
        elif aq["type"] == "yt_av":
            audio.extend(query_and_transcribe_yt(aq["query"], limit=2, is_audio_focus=True))
        time.sleep(0.3)

    # 3. VIDEO -> Transcripts & Metadata (ZERO video binaries stored)
    videos = []
    for vq in cfg["video_queries"]:
        videos.extend(query_and_transcribe_yt(vq, limit=3, is_audio_focus=False))
    for cvq in cfg.get("commons_video_queries", []):
        videos.extend(query_wikimedia_media(cvq, filetype="video", limit=2))

    md_lines = [
        f"# {cfg['display_name']} — Audio & Video Transcripts Vault",
        "",
        f"> **Harvested (UTC):** `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}`  ",
        "> **Mode:** Spoken Transcripts & Technical Notes Extracted; Heavy Audio/Video Binaries Deleted",
        "",
    ]
    transcribed_count = 0
    for item in videos + audio:
        t_txt = item.get("transcript_text") or item.get("transcript_or_notes") or item.get("summary") or ""
        if t_txt:
            transcribed_count += 1
        md_lines.append(f"## {item.get('title', 'Untitled')}")
        md_lines.append(f"- **Source:** {item.get('source')}")
        if item.get("url") or item.get("track_view_url"):
            md_lines.append(f"- **URL:** {item.get('url') or item.get('track_view_url')}")
        if item.get("channel") or item.get("show"):
            md_lines.append(f"- **Channel / Show:** {item.get('channel') or item.get('show')}")
        if item.get("duration_sec"):
            md_lines.append(f"- **Duration:** {round(float(item['duration_sec']))}s")
        md_lines.append("")
        md_lines.append(t_txt if t_txt else "_Metadata indexed; no spoken transcript available._")
        md_lines.append("")
        md_lines.append("---")
        md_lines.append("")

    (TRANSCRIPTS_DIR / f"{sys_key}_av_transcripts.md").write_text("\n".join(md_lines), encoding="utf-8")

    payload = {
        "system": sys_key,
        "display_name": cfg["display_name"],
        "harvested_at_utc": datetime.now(timezone.utc).isoformat(),
        "counts": {
            "images_indexed": len(images),
            "images_shrunk_webp": shrunk_count,
            "audio_indexed": len(audio),
            "videos_indexed": len(videos),
            "items_with_text_transcript_or_notes": transcribed_count,
        },
        "images": images,
        "audio": audio,
        "videos": videos,
    }

    out_json = VAULT_DIR / f"{sys_key}_media_research.json"
    out_json.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"    [+] {cfg['display_name']}: "
        f"Images {shrunk_count} WebP + {len(images)} Text Desc | Audio {len(audio)} | Videos {len(videos)} | Transcripts {transcribed_count}"
    )
    return payload


def write_summary_reports(results: dict, storage: dict):
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "# Multimodal Intelligence Vault (Text-Only Descriptions, Transcripts & PDF Insights)",
        "",
        f"> **Last Harvested:** `{now_str}`  ",
        "> **Scope:** LamboSpec AI, CabinetScan AI, ChronoSpec AI  ",
        "> **Private Repo Target:** `federal216/lambospec-ai`  ",
        "> **Media Storage Policy:** ZERO archived image/video/audio binaries. Visual & long-form A/V sources are converted into detailed written descriptions, transcripts, and PDF improvement takeaways only.",
        "",
        "## 1. Harvested Text Descriptions, Transcripts & Takeaways",
        "",
        "| AI System | Text Desc | Audio | Videos | Transcripts | Text Vaults |",
        "|---|---:|---:|---:|---:|---|",
    ]
    insights_payload = {"generated_utc": now_str, "policy": "text-only-no-media-archives", "systems": {}}
    insight_md = [
        "# Actionable PDF Improvement Takeaways (Derived From Visual & A/V Text Synthesis)",
        "",
        f"> **Generated (UTC):** `{now_str}`  ",
        "> **Policy:** No images or videos stored on GitHub or laptop; insights feed directly into dossier PDF enhancements.",
        "",
    ]
    for k, r in results.items():
        c = r["counts"]
        lines.append(
            f"| **{r['display_name']}** | {c['images_indexed']} | "
            f"{c['audio_indexed']} | {c['videos_indexed']} | "
            f"{c['items_with_text_transcript_or_notes']} | "
            f"`descriptions/{k}_images_descriptions.md` & `transcripts/{k}_av_transcripts.md` |"
        )
        key_takeaways = [
            (it.get("title") or "Untitled", (it.get("text_description") or it.get("transcript_text") or it.get("transcript_or_notes") or it.get("summary") or "")[:320])
            for it in (r.get("images", [])[:4] + r.get("videos", [])[:4] + r.get("audio", [])[:3])
            if (it.get("text_description") or it.get("transcript_text") or it.get("transcript_or_notes") or it.get("summary"))
        ]
        insights_payload["systems"][k] = [{"title": t, "excerpt": ex} for t, ex in key_takeaways]
        insight_md.append(f"## {r['display_name']} (`{k}`)")
        for t, ex in key_takeaways:
            insight_md.append(f"- **{t}:** {ex}")
        insight_md.append("")

    lines.extend([
        "",
        "## 2. GitHub Storage Monitor (Zero Media Archive Enforced)",
        "",
        f"- **Working Tree Size:** `{storage['working_tree_mb']} MB`",
        f"- **Git History (`.git`) Size:** `{storage['git_history_mb']} MB`",
        f"- **Thumbnails Folder Size:** `{storage['thumbnails_mb']} MB` (Target: `0.0 MB`)",
        f"- **Text-Only Policy Active:** `True`",
        "",
        "### Largest Files Currently in Repository",
    ])
    for item in storage["top_10_largest_files_mb"]:
        lines.append(f"- `{item['path']}` — `{item['size_mb']} MB`")

    (VAULT_DIR / "MULTIMODAL_VAULT_INDEX.md").write_text("\n".join(lines), encoding="utf-8")
    (VAULT_DIR / "storage_report.json").write_text(json.dumps(storage, indent=2), encoding="utf-8")
    (VAULT_DIR / "pdf_improvement_insights.md").write_text("\n".join(insight_md), encoding="utf-8")
    (VAULT_DIR / "pdf_improvement_insights.json").write_text(json.dumps(insights_payload, ensure_ascii=False, indent=2), encoding="utf-8")


def purge_archived_media():
    """Remove any leftover archived image/video binaries in thumbnails/ (descriptions remain intact)."""
    removed = 0
    if THUMBS_DIR.exists():
        for p in THUMBS_DIR.rglob("*"):
            if p.is_file() and p.suffix.lower() in {".webp", ".jpg", ".jpeg", ".png", ".mp4", ".webm", ".mkv", ".mp3", ".wav", ".ogg"}:
                p.unlink(missing_ok=True)
                removed += 1
    if removed:
        print(f"    [*] Purged {removed} archived media binary files (text-only policy).")


def main():
    print("=" * 75)
    print("  MULTIMODAL TEXT-ONLY SYNTHESIS (ZERO MEDIA ARCHIVING + PDF INSIGHTS)")
    print("  Targets: LamboSpec AI | CabinetScan AI | ChronoSpec AI")
    print("=" * 75)

    purge_archived_media()
    allow_img_bin = False

    results = {}
    for sys_key, cfg in SYSTEM_TARGETS.items():
        results[sys_key] = harvest_system(sys_key, cfg, allow_image_binaries=allow_img_bin)

    post_storage = measure_repo_storage()
    write_summary_reports(results, post_storage)

    print("\n" + "=" * 75)
    print(f"[OK] Complete! Text-only mode | Working tree: {post_storage['working_tree_mb']} MB | Thumbs: {post_storage['thumbnails_mb']} MB")
    print("=" * 75)


if __name__ == "__main__":
    main()
