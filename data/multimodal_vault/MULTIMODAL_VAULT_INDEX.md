# Multimodal Intelligence Vault (Image, Audio & Video Research)

> **Last Harvested:** `2026-11-26 11:07:42 UTC`  
> **Scope:** LamboSpec AI, CabinetScan AI, ChronoSpec AI  
> **Private Repo Target:** `federal216/lambospec-ai`

## 1. Harvested Media Summary

| AI System | Images Indexed | Audio / Podcasts | Videos Indexed | Manifest File |
|---|---:|---:|---:|---|
| **LamboSpec AI** | 12 | 4 | 9 | `data/multimodal_vault/lambospec_media_research.json` |
| **CabinetScan AI** | 10 | 3 | 9 | `data/multimodal_vault/cabinetscan_media_research.json` |
| **ChronoSpec AI** | 11 | 3 | 9 | `data/multimodal_vault/chronospec_media_research.json` |

## 2. GitHub Storage & Bandwidth Guard

- **Working Tree Size:** `25.65 MB`
- **Git History (`.git`) Size:** `16.6 MB`
- **Multimodal Vault Size:** `1.28 MB` (Soft cap: `150.0 MB`)
- **GitHub Single-File Hard Limit:** `100.0 MiB`
- **GitHub Recommended Repo Limit:** `1000.0 MB` (1 GB)
- **Space Warning Triggered:** `False`

### Largest Tracked Assets
- `public/lambospec_vip_female_presenter.mp4` — `7.02 MB`
- `lambospec_vip_female_presenter.mp4` — `7.02 MB`
- `public/lambospec_reklam_muzikli.mp4` — `3.39 MB`
- `public/lambospec_reklam_dikey.mp4` — `3.16 MB`
- `sample_report.pdf` — `0.89 MB`

## 3. Architecture Note on Raw Audio/Video Binaries
- Compact WebP thumbnails (`<= 150 KB`) and full image/audio/video metadata manifests are stored in Git.
- Raw multi-megabyte `.mp4` / `.mp3` / `.wav` recordings are intentionally kept out of Git history (store heavy binaries in Cloudflare R2, GitHub Releases, or local `C:\orkestra\video_studio\`) to avoid Git pack bloat.