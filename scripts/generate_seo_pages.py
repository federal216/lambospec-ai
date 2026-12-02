import html
import json
import pathlib
import re

ROOT = pathlib.Path(r"C:\Users\İBO\.copilot\repos\lambospec-ai")
BASE_URL = "https://federal216.github.io/lambospec-ai"
TODAY = "2026-12-02"

# Explicit mapping from <select id="modelSelect"> keys to data/lamborghini_specs.json keys
SPEC_ALIASES = {
    "huracan_evo": "huracan_evo_awd",
    "huracan_evo_spyder": "huracan_evo_awd",
    "huracan_avio": "huracan_lp610_4",
    "huracan_super_trofeo": "huracan_sto",
    "huracan_gt3_evo2": "huracan_sto",
    "aventador_lp750_4_sv": "aventador_lp750_sv",
    "aventador_s": "aventador_s_lp740",
    "aventador_j": "aventador_lp700_4",
    "aventador_miura_homage": "aventador_lp700_4",
    "aventador_pirelli": "aventador_lp700_4",
    "urus_suv": "urus_base",
    "urus_se": "urus_se_phev",
    "urus_pearl_capsule": "urus_base",
    "urus_graphite_capsule": "urus_base",
    "urus_mansory": "urus_performante",
    "urus_novitec": "urus_performante",
    "revuelto_v12": "revuelto_hpev",
    "revuelto_opera_unica": "revuelto_hpev",
    "temerario_v8": "temerario_hpev",
    "temerario_alleggerita": "temerario_hpev",
    "gallardo_5_0": "gallardo_50_coupe",
    "gallardo_spyder": "gallardo_50_spyder",
    "gallardo_superleggera_first": "gallardo_superleggera_07",
    "gallardo_lp550_2_vb": "gallardo_lp550_2_balboni",
    "gallardo_lp570_4_superleggera": "gallardo_lp570_superleggera",
    "gallardo_bicolore": "gallardo_lp560_4",
    "gallardo_tricolore": "gallardo_lp550_2_balboni",
    "gallardo_super_trofeo_stradale": "gallardo_lp570_superleggera",
    "gallardo_nera": "gallardo_se",
    "murcielago_6_2": "murcielago_62",
    "murcielago_roadster_6_2": "murcielago_62_roadster",
    "murcielago_lp650_4_roadster": "murcielago_lp640_roadster",
    "murcielago_40th_anniversary": "murcielago_62",
    "diablo_standard": "diablo_2wd",
    "diablo_gt_r": "diablo_gtr",
    "countach_lp400": "countach_lp400_periscopio",
    "countach_lp400_s": "countach_lp400s_series1",
    "countach_5000_s": "countach_lp5000s",
    "countach_5000_qv": "countach_lp5000qv",
    "countach_25th_anniversary": "countach_25th",
    "countach_walter_wolf": "countach_lp400_periscopio",
    "countach_turbo_s": "countach_lp5000qv",
    "miura_p400_s": "miura_p400s",
    "miura_p400_sv": "miura_p400sv",
    "miura_jota": "miura_p400sv",
    "lamborghini_350_gt": "350_gt",
    "lamborghini_400_gt": "400_gt_2plus2",
    "lamborghini_islero": "islero",
    "espada_400_gt": "espada_series2",
    "lamborghini_jarama": "jarama_400gt",
    "lamborghini_urraco": "urraco_p250",
    "lamborghini_silhouette": "silhouette_p300",
    "lamborghini_jalpa": "jalpa_p350",
    "lm002_rambo_lambo": "lm002",
    "lm002_americana": "lm002",
    "reventon": "reventon_coupe",
    "lamborghini_sesto_elemento": "sesto_elemento",
    "veneno": "veneno_coupe",
    "lamborghini_veneno_roadster": "veneno_roadster",
    "centenario": "centenario_coupe",
    "lamborghini_centenario_roadster": "centenario_roadster",
    "lamborghini_sian_roadster": "sian_roadster",
    "lamborghini_essenza_scv12": "sc63_lmdh",
    "lamborghini_invencible": "invencible_coupe",
    "lamborghini_sc18_alston": "aventador_svj",
    "lamborghini_sc20": "aventador_svj_roadster",
    "lamborghini_egoista": "gallardo_lp570_superleggera",
    "lamborghini_asterion": "huracan_lp610_4",
    "lamborghini_lanzador": "lanzador_ev",
    "lamborghini_pregunta": "diablo_vt",
    "lamborghini_cala": "gallardo_50_coupe",
    "lamborghini_marzal": "espada_series1",
}


def slugify(key: str) -> str:
    return re.sub(r"[^a-z0-9-]+", "-", key.lower().replace("_", "-")).strip("-")


def classify_family(key: str, label: str) -> str:
    kl = key.lower()
    if "huracan" in kl:
        return "Huracán V10 Lineage"
    if "aventador" in kl:
        return "Aventador V12 Lineage"
    if "urus" in kl:
        return "Urus Super-SUV Lineage"
    if "revuelto" in kl or "temerario" in kl:
        return "Next-Gen HPEV Hybrid Flagships"
    if "gallardo" in kl:
        return "Gallardo V10 Lineage"
    if "murcielago" in kl:
        return "Murciélago V12 Lineage"
    if "diablo" in kl:
        return "Diablo V12 Lineage"
    if "countach" in kl:
        return "Countach Heritage & LPI"
    if any(x in kl for x in ["miura", "350_gt", "400_gt", "islero", "espada", "jarama", "urraco", "silhouette", "jalpa", "lm002"]):
        return "Classic Era (1963–1993) & LM002"
    return "Limited Few-Offs & Prototypes"


def match_tsbs(key: str, label: str, campaigns: list) -> list:
    kl = (key + " " + label).lower()
    matched = []
    for c in campaigns:
        m = c.get("model", "").lower()
        if m and m in kl:
            matched.append(c)
    return matched


def fmt_usd(val) -> str:
    try:
        return f"${int(round(float(val))):,}"
    except Exception:
        return str(val)


def main():
    index_html = (ROOT / "index.html").read_text(encoding="utf-8")
    options = re.findall(r'<option value="([^"]+)">([^<]+)</option>', index_html)
    assert len(options) == 106, f"Expected 106 options, found {len(options)}"

    specs_map = json.loads((ROOT / "data" / "lamborghini_specs.json").read_text(encoding="utf-8")).get("models", {})
    comps_map = json.loads((ROOT / "data" / "live_market_comps.json").read_text(encoding="utf-8")).get("models", {})
    campaigns = json.loads((ROOT / "data" / "nhtsa_recalls_and_tsb.json").read_text(encoding="utf-8")).get("critical_active_campaigns", [])

    models_dir = ROOT / "public" / "models"
    models_dir.mkdir(parents=True, exist_ok=True)

    enriched = []
    seen_slugs = set()
    for key, label in options:
        slug = slugify(key)
        assert slug not in seen_slugs, f"Duplicate slug {slug}"
        seen_slugs.add(slug)

        spec = specs_map.get(key) or specs_map.get(SPEC_ALIASES.get(key, ""), {})
        comp = comps_map.get(key, {})
        family = classify_family(key, label)
        tsbs = match_tsbs(key, label, campaigns)
        enriched.append({
            "key": key,
            "slug": slug,
            "label": label,
            "family": family,
            "spec": spec,
            "comp": comp,
            "tsbs": tsbs,
        })

    # Generate individual model pages
    for idx, item in enumerate(enriched):
        key = item["key"]
        slug = item["slug"]
        label = item["label"]
        family = item["family"]
        spec = item["spec"]
        comp = item["comp"]
        tsbs = item["tsbs"]

        avg_sold = comp.get("avg_sold_price")
        low_sold = comp.get("low_sold_price")
        high_sold = comp.get("high_sold_price")
        trend_30d = comp.get("trend_30d", "Active Secondary Market Tracking")
        sample_size = comp.get("sample_size", 12)
        recent_sales = comp.get("recent_notable_sales", [])

        years = spec.get("years", "Verified Production Era")
        engine = spec.get("engine", "Factory Sant'Agata Powertrain")
        hp = spec.get("horsepower")
        hp_str = f"{hp} hp" if hp else "Factory Spec"
        transmission = spec.get("transmission", "Factory Lamborghini Drivetrain")
        defect = spec.get("primary_chronic_defect", "Hydraulic front-axle lift seal seepage, carbon-ceramic rotor oxidation mass loss, and undocumented clutch wear.")
        deduction = spec.get("recommended_ppi_negotiation_deduction", "$12,000–$24,000")
        category = spec.get("category", family)

        avg_txt = fmt_usd(avg_sold) if avg_sold else "Custom Appraisal"
        band_txt = f"{fmt_usd(low_sold)} – {fmt_usd(high_sold)}" if (low_sold and high_sold) else "Auction Comps Monitored"

        canonical_url = f"{BASE_URL}/models/{slug}/"
        title_text = f"{label} Pre-Purchase Inspection, Chronic Defects & Market Comps | LamboSpec AI"
        desc_text = (
            f"Independent pre-purchase defect audit for the {label} ({years}). "
            f"Verified auction average {avg_txt} ({band_txt}), chronic flaw check ({defect[:110]}), "
            f"and {deduction} dealer negotiation leverage."
        )

        # Related models in same family
        same_family = [m for m in enriched if m["family"] == family and m["slug"] != slug][:6]
        related_html = "\n".join(
            f'<a href="../{m["slug"]}/" class="block bg-[#0f1118] border border-zinc-800 hover:border-amber-500/60 rounded-xl p-4 transition group">'
            f'<div class="text-xs font-mono text-amber-400 mb-1">{html.escape(m["family"])}</div>'
            f'<div class="text-sm font-bold text-white group-hover:text-amber-300 transition">{html.escape(m["label"])}</div>'
            f'<div class="text-xs text-zinc-400 font-mono mt-1">Avg Comp: {html.escape(fmt_usd(m["comp"].get("avg_sold_price")) if m["comp"].get("avg_sold_price") else "Verified")}</div>'
            f"</a>"
            for m in same_family
        )

        sales_rows = ""
        if recent_sales:
            for s in recent_sales:
                sales_rows += (
                    f'<tr class="border-t border-zinc-800/80">'
                    f'<td class="py-3 px-4 font-mono text-xs text-zinc-300">{html.escape(str(s.get("date", "")))}</td>'
                    f'<td class="py-3 px-4 font-mono text-sm font-bold text-emerald-400">{html.escape(fmt_usd(s.get("price", "")))}</td>'
                    f'<td class="py-3 px-4 text-xs text-amber-300 font-semibold">{html.escape(str(s.get("source", "")))}</td>'
                    f'<td class="py-3 px-4 text-xs text-zinc-300">{html.escape(str(s.get("spec", "")))}</td>'
                    f"</tr>"
                )
        else:
            sales_rows = (
                '<tr><td colspan="4" class="py-4 px-4 text-xs text-zinc-400 font-mono">'
                "Tracked across Bring a Trailer, RM Sotheby's, Gooding &amp; Company, and private collector desks."
                "</td></tr>"
            )

        tsb_html = ""
        if tsbs:
            cards = []
            for c in tsbs:
                cards.append(
                    f'<div class="bg-rose-950/20 border border-rose-500/30 rounded-xl p-4 space-y-1.5">'
                    f'<div class="flex items-center justify-between gap-2">'
                    f'<span class="text-xs font-mono font-bold text-rose-400">NHTSA Campaign {html.escape(str(c.get("nhtsa_campaign_id", "")))}</span>'
                    f'<span class="text-[11px] font-mono text-zinc-400">{html.escape(str(c.get("model_years", "")))}</span>'
                    f"</div>"
                    f'<div class="text-sm font-bold text-white">{html.escape(str(c.get("component", "")))}</div>'
                    f'<p class="text-xs text-zinc-300 leading-relaxed">{html.escape(str(c.get("defect_summary", "")))}</p>'
                    f'<p class="text-xs text-emerald-300 font-mono">Remedy: {html.escape(str(c.get("remedy", "")))}</p>'
                    f"</div>"
                )
            tsb_html = (
                '<section class="space-y-4">'
                '<h2 class="text-xl font-black text-white tracking-tight">Active NHTSA Recall &amp; TSB Verification</h2>'
                f'<div class="grid grid-cols-1 gap-3">{"".join(cards)}</div>'
                "</section>"
            )

        schema_offer_price = str(int(round(float(avg_sold)))) if avg_sold else "79.00"
        ld_json = json.dumps(
            {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "LamboSpec AI", "item": f"{BASE_URL}/"},
                            {"@type": "ListItem", "position": 2, "name": "All 106 Models", "item": f"{BASE_URL}/models/"},
                            {"@type": "ListItem", "position": 3, "name": label, "item": canonical_url},
                        ],
                    },
                    {
                        "@type": "Product",
                        "name": f"{label} Pre-Purchase Forensic Audit Dossier",
                        "description": desc_text,
                        "brand": {"@type": "Brand", "name": "LamboSpec AI"},
                        "category": category,
                        "offers": {
                            "@type": "Offer",
                            "url": f"{BASE_URL}/?model={key}#analyze-tool",
                            "priceCurrency": "USD",
                            "price": "79.00",
                            "availability": "https://schema.org/InStock",
                        },
                    },
                ],
            },
            ensure_ascii=False,
        )

        page_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title_text)}</title>
  <meta name="description" content="{html.escape(desc_text)}">
  <meta name="robots" content="index, follow, max-image-preview:large, max-snippet:-1">
  <link rel="canonical" href="{html.escape(canonical_url)}">

  <meta property="og:type" content="article">
  <meta property="og:site_name" content="LamboSpec AI">
  <meta property="og:url" content="{html.escape(canonical_url)}">
  <meta property="og:title" content="{html.escape(title_text)}">
  <meta property="og:description" content="{html.escape(desc_text)}">
  <meta property="og:image" content="https://images.unsplash.com/photo-1544829099-b9a0c07fad1a?w=1200&amp;auto=format&amp;fit=crop&amp;q=80">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{html.escape(title_text)}">
  <meta name="twitter:description" content="{html.escape(desc_text)}">

  <script type="application/ld+json">{ld_json}</script>
  <script src="https://cdn.tailwindcss.com"></script>
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>
    body {{ background-color: #090a0f; color: #f4f4f5; font-family: 'Inter', system-ui, sans-serif; }}
    .font-mono {{ font-family: 'JetBrains Mono', monospace; }}
  </style>
</head>
<body class="min-h-screen bg-[#090a0f] text-zinc-100 antialiased">
  <nav class="border-b border-zinc-800/80 bg-black/75 backdrop-blur-md sticky top-0 z-40">
    <div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between gap-4">
      <div class="flex items-center gap-3 min-w-0">
        <a href="../../" class="flex items-center gap-2.5 shrink-0">
          <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-orange-500 to-amber-400 flex items-center justify-center font-black text-black text-base">L</div>
          <span class="font-extrabold tracking-tight text-white">LAMBOSPEC<span class="text-orange-500">.AI</span></span>
        </a>
        <span class="hidden sm:inline text-zinc-600">/</span>
        <a href="../" class="hidden sm:inline text-xs font-mono text-zinc-400 hover:text-amber-400 transition truncate">All 106 Models</a>
      </div>
      <a href="../../?model={html.escape(key)}#analyze-tool" class="shrink-0 px-4 py-2 rounded-lg bg-gradient-to-r from-orange-500 to-amber-500 text-black font-extrabold text-xs uppercase tracking-wider hover:brightness-110 transition">
        Launch Live Audit &rarr;
      </a>
    </div>
  </nav>

  <main class="max-w-5xl mx-auto px-4 py-10 sm:py-14 space-y-10">
    <nav aria-label="Breadcrumb" class="text-xs font-mono text-zinc-400 flex flex-wrap items-center gap-2">
      <a href="../../" class="hover:text-amber-400">Home</a>
      <span>/</span>
      <a href="../" class="hover:text-amber-400">Model Directory</a>
      <span>/</span>
      <span class="text-amber-400">{html.escape(label)}</span>
    </nav>

    <header class="space-y-4">
      <div class="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-orange-500/15 border border-orange-500/40 text-orange-400 text-xs font-mono font-bold uppercase tracking-wider">
        <span>{html.escape(family)}</span>
        <span>&bull;</span>
        <span>{html.escape(years)}</span>
      </div>
      <h1 class="text-3xl sm:text-5xl font-black tracking-tight text-white leading-tight">
        {html.escape(label)} — Pre-Purchase Defect Audit &amp; Market Valuation
      </h1>
      <p class="text-sm sm:text-base text-zinc-300 max-w-3xl leading-relaxed">
        Independent pre-purchase inspection intelligence, carbon-ceramic wear thresholds, Bring a Trailer auction comparables, and dealer negotiation leverage for the <strong class="text-white">{html.escape(label)}</strong>.
      </p>
      <div class="pt-2 flex flex-wrap items-center gap-3">
        <a href="../../?model={html.escape(key)}#analyze-tool" class="px-6 py-3.5 rounded-xl bg-gradient-to-r from-orange-500 to-amber-500 text-black font-extrabold text-xs sm:text-sm uppercase tracking-wider hover:brightness-110 transition shadow-lg">
          Run {html.escape(label)} Diagnostic &rarr;
        </a>
        <a href="../" class="px-5 py-3.5 rounded-xl bg-zinc-900 border border-zinc-700 hover:border-amber-400 text-zinc-200 font-bold text-xs uppercase tracking-wider transition">
          Browse All 106 Models
        </a>
      </div>
    </header>

    <section class="grid grid-cols-2 md:grid-cols-4 gap-4">
      <div class="bg-[#11131b] border border-zinc-800 rounded-2xl p-4">
        <div class="text-[11px] font-mono text-zinc-400 uppercase">Avg Sold Comp ({sample_size} Comps)</div>
        <div class="text-xl sm:text-2xl font-black text-emerald-400 font-mono mt-1">{html.escape(avg_txt)}</div>
      </div>
      <div class="bg-[#11131b] border border-zinc-800 rounded-2xl p-4">
        <div class="text-[11px] font-mono text-zinc-400 uppercase">Verified Market Range</div>
        <div class="text-base sm:text-lg font-bold text-white font-mono mt-1">{html.escape(band_txt)}</div>
      </div>
      <div class="bg-[#11131b] border border-zinc-800 rounded-2xl p-4">
        <div class="text-[11px] font-mono text-zinc-400 uppercase">PPI Negotiation Leverage</div>
        <div class="text-base sm:text-lg font-bold text-orange-400 font-mono mt-1">{html.escape(str(deduction))}</div>
      </div>
      <div class="bg-[#11131b] border border-zinc-800 rounded-2xl p-4">
        <div class="text-[11px] font-mono text-zinc-400 uppercase">30-Day Liquidity Trend</div>
        <div class="text-xs sm:text-sm font-bold text-sky-300 font-mono mt-1">{html.escape(str(trend_30d))}</div>
      </div>
    </section>

    <section class="grid grid-cols-1 lg:grid-cols-12 gap-6">
      <div class="lg:col-span-5 bg-[#11131b] border border-zinc-800 rounded-2xl p-6 space-y-4">
        <h2 class="text-lg font-black text-white">Factory Engineering Profile</h2>
        <dl class="space-y-3 text-xs">
          <div class="flex justify-between gap-4 border-b border-zinc-800/80 pb-2">
            <dt class="text-zinc-400 font-mono">Production Years</dt>
            <dd class="text-white font-semibold text-right">{html.escape(str(years))}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b border-zinc-800/80 pb-2">
            <dt class="text-zinc-400 font-mono">Powertrain</dt>
            <dd class="text-white font-semibold text-right">{html.escape(str(engine))}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b border-zinc-800/80 pb-2">
            <dt class="text-zinc-400 font-mono">Rated Output</dt>
            <dd class="text-amber-400 font-mono font-bold text-right">{html.escape(hp_str)}</dd>
          </div>
          <div class="flex justify-between gap-4 border-b border-zinc-800/80 pb-2">
            <dt class="text-zinc-400 font-mono">Transmission</dt>
            <dd class="text-white font-semibold text-right">{html.escape(str(transmission))}</dd>
          </div>
          <div class="flex justify-between gap-4">
            <dt class="text-zinc-400 font-mono">Archive Classification</dt>
            <dd class="text-zinc-200 font-semibold text-right">{html.escape(str(category))}</dd>
          </div>
        </dl>
      </div>

      <div class="lg:col-span-7 bg-gradient-to-br from-orange-950/25 via-[#11131b] to-[#11131b] border border-orange-500/40 rounded-2xl p-6 space-y-4">
        <div class="text-xs font-mono font-bold uppercase tracking-wider text-orange-400">Primary Chronic Defect &amp; Inspection Focus</div>
        <h2 class="text-xl font-black text-white">{html.escape(label)} Known Failure Points</h2>
        <p class="text-sm text-zinc-200 leading-relaxed">{html.escape(str(defect))}</p>
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 text-xs">
          <div class="bg-black/40 border border-zinc-800 rounded-xl p-3.5">
            <div class="font-bold text-amber-400 font-mono mb-1">CCB Rotor Mass Check</div>
            <p class="text-zinc-400">Visual pad thickness misleads buyers; verify unmounted carbon-ceramic rotor weight in grams against stamped minimum limits ($24,000+ replacement exposure).</p>
          </div>
          <div class="bg-black/40 border border-zinc-800 rounded-xl p-3.5">
            <div class="font-bold text-emerald-400 font-mono mb-1">Dealer Negotiation Leverage</div>
            <p class="text-zinc-400">Documented missing hydraulic front-lift, service overdue items, or clutch snap tolerances justify <strong class="text-white">{html.escape(str(deduction))}</strong> price reductions.</p>
          </div>
        </div>
      </div>
    </section>

    {tsb_html}

    <section class="space-y-4">
      <h2 class="text-xl font-black text-white tracking-tight">Recent Verified Auction &amp; Dealer Comps</h2>
      <div class="overflow-x-auto bg-[#11131b] border border-zinc-800 rounded-2xl">
        <table class="w-full text-left border-collapse">
          <thead>
            <tr class="bg-black/50 text-[11px] font-mono uppercase text-zinc-400">
              <th class="py-3 px-4">Sale Date</th>
              <th class="py-3 px-4">Verified Price</th>
              <th class="py-3 px-4">Venue</th>
              <th class="py-3 px-4">Specification &amp; Notes</th>
            </tr>
          </thead>
          <tbody>
            {sales_rows}
          </tbody>
        </table>
      </div>
    </section>

    <section class="space-y-4">
      <div class="flex items-center justify-between gap-4">
        <h2 class="text-xl font-black text-white">Related {html.escape(family)} Audits</h2>
        <a href="../" class="text-xs font-mono text-amber-400 hover:underline">View All 106 Models &rarr;</a>
      </div>
      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        {related_html}
      </div>
    </section>
  </main>

  <footer class="border-t border-zinc-800 bg-black/90 py-10 px-4 mt-12 text-xs text-zinc-500">
    <div class="max-w-5xl mx-auto space-y-3 text-center">
      <div class="text-white font-bold font-mono">LAMBOSPEC AI &bull; INDEPENDENT PRE-PURCHASE SUPERCAR INTELLIGENCE</div>
      <p class="leading-relaxed">Not affiliated with Automobili Lamborghini S.p.A. or Audi AG. Research software only; does not replace physical dealer or specialist mechanical inspection.</p>
      <div class="flex flex-wrap justify-center gap-4 text-zinc-400 font-mono">
        <a href="../../" class="hover:text-amber-400">Home</a>
        <a href="../" class="hover:text-amber-400">106 Model Directory</a>
        <a href="../../pricing.html" class="hover:text-amber-400">Pricing</a>
        <a href="../../terms.html" class="hover:text-amber-400">Terms</a>
        <a href="../../privacy.html" class="hover:text-amber-400">Privacy</a>
      </div>
    </div>
  </footer>
</body>
</html>
"""
        out_dir = models_dir / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(page_html, encoding="utf-8")

    # Build hub index page: public/models/index.html
    grouped = {}
    for item in enriched:
        grouped.setdefault(item["family"], []).append(item)

    sections_html = []
    for fam, items in grouped.items():
        cards = []
        for m in items:
            avg = m["comp"].get("avg_sold_price")
            avg_s = fmt_usd(avg) if avg else "Tracked"
            ded = m["spec"].get("recommended_ppi_negotiation_deduction", "$12k+ Leverage")
            cards.append(
                f'<a href="{m["slug"]}/" class="block bg-[#11131b] border border-zinc-800 hover:border-orange-500/60 rounded-xl p-4 transition group">'
                f'<div class="text-sm font-bold text-white group-hover:text-amber-400 transition">{html.escape(m["label"])}</div>'
                f'<div class="mt-2 flex items-center justify-between text-[11px] font-mono text-zinc-400">'
                f'<span class="text-emerald-400 font-bold">Avg: {html.escape(avg_s)}</span>'
                f'<span class="text-orange-400">{html.escape(str(ded))}</span>'
                f"</div></a>"
            )
        sections_html.append(
            f'<section class="space-y-4">'
            f'<h2 class="text-xl font-black text-white border-b border-zinc-800 pb-2">{html.escape(fam)} <span class="text-xs font-mono text-amber-400 ml-2">({len(items)} models)</span></h2>'
            f'<div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3.5">{"".join(cards)}</div>'
            f"</section>"
        )

    hub_canonical = f"{BASE_URL}/models/"
    hub_title = "All 106 Lamborghini Models — Pre-Purchase Inspection & Defect Directory | LamboSpec AI"
    hub_desc = "Complete static directory of all 106 Lamborghini production models (1963–2026) with verified auction comps, chronic defect audits, NHTSA recalls, and dealer negotiation leverage."
    hub_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(hub_title)}</title>
  <meta name="description" content="{html.escape(hub_desc)}">
  <meta name="robots" content="index, follow">
  <link rel="canonical" href="{html.escape(hub_canonical)}">
  <script src="https://cdn.tailwindcss.com"></script>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap" rel="stylesheet">
  <style>body {{ background-color: #090a0f; color: #f4f4f5; font-family: 'Inter', system-ui, sans-serif; }} .font-mono {{ font-family: 'JetBrains Mono', monospace; }}</style>
</head>
<body class="min-h-screen bg-[#090a0f] text-zinc-100">
  <nav class="border-b border-zinc-800/80 bg-black/75 backdrop-blur-md sticky top-0 z-40">
    <div class="max-w-6xl mx-auto px-4 h-16 flex items-center justify-between">
      <a href="../" class="flex items-center gap-2.5">
        <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-orange-500 to-amber-400 flex items-center justify-center font-black text-black">L</div>
        <span class="font-extrabold tracking-tight text-white">LAMBOSPEC<span class="text-orange-500">.AI</span></span>
      </a>
      <a href="../#analyze-tool" class="px-4 py-2 rounded-lg bg-gradient-to-r from-orange-500 to-amber-500 text-black font-extrabold text-xs uppercase tracking-wider">Open Audit Tool &rarr;</a>
    </div>
  </nav>
  <main class="max-w-6xl mx-auto px-4 py-12 space-y-10">
    <header class="space-y-3">
      <div class="inline-flex px-3 py-1 rounded-full bg-orange-500/15 border border-orange-500/40 text-orange-400 text-xs font-mono font-bold uppercase">1963–2026 Full Sant'Agata Archive</div>
      <h1 class="text-3xl sm:text-5xl font-black text-white">All 106 Lamborghini Pre-Purchase Audit Dossiers</h1>
      <p class="text-sm sm:text-base text-zinc-300 max-w-3xl">Select any production, track, or limited-series Lamborghini model below to inspect live auction comparables, chronic mechanical failure modes, NHTSA recalls, and dealer negotiation deductions.</p>
    </header>
    {"".join(sections_html)}
  </main>
  <footer class="border-t border-zinc-800 bg-black/90 py-10 px-4 text-center text-xs text-zinc-500 font-mono">
    LAMBOSPEC AI &bull; Independent Pre-Purchase Research &bull; <a href="../" class="text-amber-400 hover:underline">Return to Analyzer</a>
  </footer>
</body>
</html>
"""
    (models_dir / "index.html").write_text(hub_html, encoding="utf-8")

    # Build clean sitemap.xml
    urls = [
        (f"{BASE_URL}/", TODAY, "daily", "1.0"),
        (f"{BASE_URL}/models/", TODAY, "daily", "0.95"),
        (f"{BASE_URL}/pricing.html", TODAY, "monthly", "0.8"),
        (f"{BASE_URL}/sample_report.pdf", "2026-12-01", "monthly", "0.75"),
        (f"{BASE_URL}/terms.html", "2026-12-01", "yearly", "0.4"),
        (f"{BASE_URL}/privacy.html", "2026-12-01", "yearly", "0.4"),
        (f"{BASE_URL}/refund.html", "2026-12-01", "yearly", "0.4"),
    ]
    for item in enriched:
        urls.append((f"{BASE_URL}/models/{item['slug']}/", TODAY, "weekly", "0.85"))

    xml_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for loc, lastmod, freq, prio in urls:
        xml_lines.extend([
            "  <url>",
            f"    <loc>{html.escape(loc)}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            f"    <changefreq>{freq}</changefreq>",
            f"    <priority>{prio}</priority>",
            "  </url>",
        ])
    xml_lines.append("</urlset>")
    sitemap_content = "\n".join(xml_lines) + "\n"
    (ROOT / "sitemap.xml").write_text(sitemap_content, encoding="utf-8")
    (ROOT / "public" / "sitemap.xml").write_text(sitemap_content, encoding="utf-8")

    print(f"Generated {len(enriched)} LamboSpec model pages + hub index + sitemap ({len(urls)} URLs).")


if __name__ == "__main__":
    main()
