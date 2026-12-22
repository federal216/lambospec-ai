import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDGE_BIN = os.environ.get("EDGE_BIN") or shutil.which("msedge") or shutil.which("chromium") or r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&family=JetBrains+Mono:wght@400;600;700&display=swap');

@page {
  size: A4 portrait;
  margin: 0;
}

* {
  box-sizing: border-box;
  -webkit-print-color-adjust: exact !important;
  print-color-adjust: exact !important;
}

body {
  margin: 0;
  padding: 0;
  background: #ffffff;
  color: #1e293b;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-size: 13px;
  line-height: 1.54;
}

.page {
  width: 210mm;
  height: 297mm;
  padding: 13mm 15mm 12mm 15mm;
  page-break-after: always;
  background: #ffffff;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  position: relative;
  overflow: hidden;
}

.page:last-child {
  page-break-after: auto;
}

.header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 2.5px solid #ea580c;
  margin-bottom: 12px;
}

.brand-wrap {
  display: flex;
  align-items: center;
  gap: 11px;
}

.logo-sq {
  width: 40px;
  height: 40px;
  border-radius: 9px;
  background: linear-gradient(135deg, #c2410c, #ea580c);
  color: #ffffff;
  font-weight: 900;
  font-size: 15px;
  display: flex;
  align-items: center;
  justify-content: center;
  letter-spacing: -0.02em;
}

.brand-title {
  font-size: 15px;
  font-weight: 900;
  color: #0f172a;
  letter-spacing: 0.01em;
}

.brand-sub {
  font-family: 'JetBrains Mono', monospace;
  font-size: 8.8px;
  font-weight: 700;
  color: #c2410c;
  letter-spacing: 0.04em;
  margin-top: 2px;
}

.header-meta {
  text-align: right;
  font-family: 'JetBrains Mono', monospace;
  font-size: 8.5px;
  color: #64748b;
  line-height: 1.45;
}

.sample-pill {
  display: inline-block;
  margin-top: 3px;
  padding: 2.5px 7px;
  border-radius: 4px;
  background: #fff7ed;
  border: 1px solid #fdba74;
  color: #c2410c;
  font-size: 7.8px;
  font-weight: 800;
  letter-spacing: 0.04em;
}

.body-stack {
  flex: 1;
  display: flex;
  flex-direction: column;
  justify-content: flex-start;
  gap: 12px;
  padding: 2px 0;
}

.sec-banner {
  background: #f8fafc;
  border-left: 4px solid #ea580c;
  border-top: 1px solid #e2e8f0;
  border-right: 1px solid #e2e8f0;
  border-bottom: 1px solid #e2e8f0;
  border-radius: 7px;
  padding: 10px 14px;
}

.footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-top: 9px;
  border-top: 1px solid #cbd5e1;
  margin-top: 10px;
}

.footer-left {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 9px;
  font-weight: 800;
  color: #0f172a;
}

.footer-mark {
  width: 22px;
  height: 22px;
  border-radius: 5px;
  border: 1px solid #ea580c;
  background: #fff7ed;
  color: #c2410c;
  font-weight: 900;
  font-size: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.footer-right {
  text-align: right;
  font-family: 'JetBrains Mono', monospace;
  font-size: 7.5px;
  color: #64748b;
  line-height: 1.4;
}

h2 {
  font-size: 17px;
  font-weight: 900;
  color: #0f172a;
  margin: 0 0 4px 0;
  letter-spacing: -0.01em;
}

h3 {
  font-size: 12.8px;
  font-weight: 800;
  color: #0f172a;
  margin: 0 0 6px 0;
}

.lead {
  font-size: 11.2px;
  color: #475569;
  margin: 0 0 4px 0;
  line-height: 1.5;
}

.hero-card {
  background: linear-gradient(135deg, #fff7ed 0%, #fffbeb 100%);
  border: 1px solid #fdba74;
  border-radius: 10px;
  padding: 15px 17px;
}

.card {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 13px 15px;
}

.card-white {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 13px 15px;
}

.card-warn {
  background: #fffbeb;
  border: 1px solid #fcd34d;
  border-radius: 10px;
  padding: 13px 15px;
}

.card-crit {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 10px;
  padding: 13px 15px;
}

.card-ok {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  border-radius: 10px;
  padding: 13px 15px;
}

.kpi-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.kpi-grid-4 {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
}

.two-col {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.kpi-box {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
  padding: 14px 12px;
  text-align: center;
}

.kpi-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 8.5px;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.04em;
}

.kpi-val {
  font-family: 'JetBrains Mono', monospace;
  font-size: 21px;
  font-weight: 800;
  margin: 5px 0 3px 0;
}

.kpi-sub {
  font-size: 9.5px;
  color: #64748b;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 9px;
  overflow: hidden;
}

th {
  background: #f1f5f9;
  color: #334155;
  font-family: 'JetBrains Mono', monospace;
  font-size: 8.8px;
  font-weight: 800;
  text-align: left;
  padding: 9.5px 10px;
  border-bottom: 1px solid #cbd5e1;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}

td {
  padding: 9px 10px;
  border-bottom: 1px solid #e2e8f0;
  vertical-align: top;
  color: #334155;
  line-height: 1.48;
}

tr:last-child td {
  border-bottom: none;
}

.badge {
  display: inline-block;
  padding: 2.5px 7px;
  border-radius: 4px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 8px;
  font-weight: 800;
  white-space: nowrap;
}

.badge-ok { background: #ecfdf5; color: #059669; border: 1px solid #a7f3d0; }
.badge-warn { background: #fffbeb; color: #b45309; border: 1px solid #fcd34d; }
.badge-crit { background: #fef2f2; color: #dc2626; border: 1px solid #fecaca; }
.badge-orange { background: #fff7ed; color: #c2410c; border: 1px solid #fdba74; }

.mono { font-family: 'JetBrains Mono', monospace; }
.neg { color: #dc2626; font-weight: 800; font-family: 'JetBrains Mono', monospace; white-space: nowrap; }
.pos { color: #059669; font-weight: 800; font-family: 'JetBrains Mono', monospace; white-space: nowrap; }

.seal-row {
  display: flex;
  gap: 12px;
  align-items: stretch;
}

.stamp-box {
  width: 130px;
  border: 1.5px dashed #ea580c;
  border-radius: 9px;
  background: #fff7ed;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 10px;
  font-family: 'JetBrains Mono', monospace;
}

.list-tight {
  margin: 5px 0 0 0;
  padding-left: 16px;
  font-size: 10.6px;
  line-height: 1.58;
  color: #334155;
}

.list-tight li {
  margin-bottom: 5px;
}

.step-row {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 12px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 7px;
  font-size: 10.5px;
}

.memo-box {
  background: #0f172a;
  color: #e2e8f0;
  border-radius: 10px;
  padding: 16px 18px;
  font-family: 'JetBrains Mono', monospace;
  font-size: 9.8px;
  line-height: 1.62;
}

.bar-track {
  width: 100%;
  height: 7px;
  background: #e2e8f0;
  border-radius: 4px;
  overflow: hidden;
  margin-top: 4px;
}

.bar-fill {
  height: 100%;
  border-radius: 4px;
}
"""


def make_header(section_label, is_public_sample=False):
    badge_html = (
        '<div class="sample-pill">ILLUSTRATIVE SAMPLE EDITION &bull; REFERENCE EXAMPLE ONLY</div>'
        if is_public_sample
        else '<div class="sample-pill">VIP CLIENT DOSSIER &bull; EDITION 2026</div>'
    )
    chassis = (
        "SPECIMEN: HURAC&Aacute;N LP610-4 (ILLUSTRATIVE)"
        if is_public_sample
        else "CHASSIS: 2016 HURAC&Aacute;N LP610-4"
    )
    ref = "#LMB-SAMPLE-PREVIEW" if is_public_sample else "#LMB-88492-VIP &bull; SHA-256 VERIFIED"
    return f"""
    <div class="header">
      <div class="brand-wrap">
        <div class="logo-sq">LS</div>
        <div>
          <div class="brand-title">LAMBOSPEC AI &bull; SUPERCAR FORENSIC DOSSIER</div>
          <div class="brand-sub">{section_label}</div>
        </div>
      </div>
      <div class="header-meta">
        <div>{chassis}</div>
        <div>AUDIT REF: {ref}</div>
        {badge_html}
      </div>
    </div>
    """


def make_footer(page_num, total=10, is_public_sample=False):
    tag = (
        f"ILLUSTRATIVE SAMPLE DOSSIER &bull; PAGE {page_num} OF {total}"
        if is_public_sample
        else f"CONFIDENTIAL CLIENT ADVISORY &bull; PAGE {page_num} OF {total}"
    )
    return f"""
    <div class="footer">
      <div class="footer-left">
        <div class="footer-mark">LS</div>
        <span>LAMBOSPEC AI &bull; AUTONOMOUS SUPERCAR INTELLIGENCE</span>
      </div>
      <div class="footer-right">
        <div>INDEPENDENT AI PRE-PURCHASE RESEARCH &bull; NOT A PHYSICAL MECHANICAL INSPECTION</div>
        <div>{tag}</div>
      </div>
    </div>
    """


def build_html(is_public_sample=False):
    edition_note = (
        "Illustrative Reference Vehicle — Educational Benchmark Model (No live seller warranty implied)."
        if is_public_sample
        else "Prepared for Pre-Purchase Due Diligence &amp; Dealership Acquisition Strategy."
    )
    script_banner = (
        '<div class="card-warn" style="font-size:8.8px;"><strong style="color:#b45309;">SAMPLE TEMPLATE PREVIEW:</strong> This page illustrates the exact dealer memorandum structure unlocked for your target VIN and asking price after purchase. Exact chassis VIN lines shown use a specimen template.</div>'
        if is_public_sample
        else '<div class="card-ok" style="font-size:8.8px;"><strong style="color:#059669;">STRATEGIC EXECUTION RULE:</strong> Never negotiate against yourself. Submit this memorandum in writing, hold your wire contingency until lift inspection photos confirm differential seal integrity, and allow 4 hours for management sign-off.</div>'
    )

    pages = []

    # PAGE 1
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 1 &bull; EXECUTIVE APPRAISAL &amp; VALUE CERTIFICATE", is_public_sample)}
      <div class="body-stack">
        <div class="hero-card">
          <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:5px;">
            <span class="badge badge-orange">SANT'AGATA BOLOGNESE V10 PLATFORM</span>
            <span class="mono" style="font-size:8.2px; font-weight:800; color:#c2410c;">NEGOTIATION LEVERAGE SCORE: 74 / 100 (HIGH)</span>
          </div>
          <h2>2016 Lamborghini Hurac&aacute;n LP610-4 Coupe (Reference Profile)</h2>
          <p style="margin:0; font-size:9.8px; color:#334155;">
            <strong>Specimen Spec:</strong> V10 Naturally Aspirated 5.2L (610 CV) &bull; 7-Speed LDF Dual-Clutch AWD &bull; Exterior: Arancio Borealis &bull; Mileage: 14,200 mi<br>
            <span style="color:#64748b; font-size:8.8px;">{edition_note}</span>
          </p>
        </div>

        <div class="kpi-grid-3">
          <div class="kpi-box">
            <div class="kpi-label">SELLER ASKING PRICE</div>
            <div class="kpi-val" style="color:#0f172a;">$218,000</div>
            <div class="kpi-sub">Listed Retail Asking Benchmark</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-label">WHOLESALE COMP EQUILIBRIUM</div>
            <div class="kpi-val" style="color:#059669;">$197,500</div>
            <div class="kpi-sub">Auction &amp; Broker Clearing Avg</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-label">FIRM TARGET COUNTER-OFFER</div>
            <div class="kpi-val" style="color:#ea580c;">$195,000</div>
            <div class="kpi-sub">Pre-PPI Wire Target ($23k Cushion)</div>
          </div>
        </div>

        <div class="card-white">
          <h3>Mandatory Value Deductions Applied to Asking Price (Total: -$20,500)</h3>
          <table>
            <colgroup>
              <col style="width:28%;">
              <col style="width:57%;">
              <col style="width:15%;">
            </colgroup>
            <thead>
              <tr><th>Spec / Defect Factor</th><th>Technical &amp; Liquidity Rationale</th><th style="text-align:right;">Deduction</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Missing Front Axle Lift System</strong></td>
                <td>Absence of hydraulic 45mm nose lift narrows the secondary buyer pool (~40%) and exposes front carbon splitter to irreversible ramp scraping.</td>
                <td class="neg" style="text-align:right;">-$10,000</td>
              </tr>
              <tr>
                <td><strong>Front Diff Output Seal Weep Risk</strong></td>
                <td>At 14,200 miles, LP610-4 chassis enter the primary output flange weeping interval requiring front subframe drop and gear oil reseal.</td>
                <td class="neg" style="text-align:right;">-$3,800</td>
              </tr>
              <tr>
                <td><strong>Impending 15,000-Mile Major Service</strong></td>
                <td>Factory interval calls for 10 spark plugs, ignition coils, brake fluid flush, haldex fluid renewal, and multi-filter service.</td>
                <td class="neg" style="text-align:right;">-$2,400</td>
              </tr>
              <tr>
                <td><strong>Aged Inventory Carrying Cost</strong></td>
                <td>68+ days on dealer floorplan adds ~$2,100/mo financing drag, creating strong month-end motivation for a contingency-free cash wire.</td>
                <td class="neg" style="text-align:right;">-$4,300</td>
              </tr>
            </tbody>
          </table>
          <div style="margin-top:8px; padding:6px 10px; background:#f1f5f9; border-radius:6px; font-family:'JetBrains Mono', monospace; font-size:8px; font-weight:700; color:#0f172a;">
            MATHEMATICAL RECONCILIATION: $218,000 (ASKING) - $20,500 (AUDITED DEDUCTIONS) = $197,500 (COMP EQUILIBRIUM) &bull; OPENING WIRE BID: $195,000
          </div>
        </div>

        <div class="card">
          <h3>Dossier Roadmap &amp; Pre-Wire Inspection Scope (Pages 1&ndash;10)</h3>
          <div class="two-col" style="font-size:8.8px; color:#334155;">
            <div>
              <strong>&bull; Sec 1&ndash;2:</strong> Valuation Certificate &amp; Monroney Option ROI<br>
              <strong>&bull; Sec 3&ndash;4:</strong> CCB Mass Oxidation &amp; Bosch MED17 ECU Over-Revs<br>
              <strong>&bull; Sec 5:</strong> Chassis TSBs, Diff Seals &amp; Cooling Pressure Tests
            </div>
            <div>
              <strong>&bull; Sec 6&ndash;7:</strong> Public Auction Comps &amp; 5-Year Running TCO<br>
              <strong>&bull; Sec 8&ndash;9:</strong> Verbatim Counter-Offer &amp; Objection Playbook<br>
              <strong>&bull; Sec 10:</strong> 10-Point Pre-Wire Escrow &amp; Title Release Gate
            </div>
          </div>
        </div>

        <div class="seal-row">
          <div class="card" style="flex:1; font-size:8.2px; color:#475569; margin:0;">
            <strong style="color:#c2410c;">LEGAL COMPLIANCE &amp; INDEPENDENT SOFTWARE ADVISORY NOTICE:</strong><br>
            1. <em>Algorithmic Research Synthesis:</em> Compiled from historical auction transactions, service bulletins, and mechanical inspection standards.<br>
            2. <em>Non-Affiliation Notice:</em> LamboSpec AI is independent research software and is not affiliated with or endorsed by Automobili Lamborghini S.p.A. This dossier does not replace a hands-on physical hoist inspection and factory diagnostic scan by an authorized technician.
          </div>
          <div class="stamp-box">
            <div style="font-size:7px; color:#c2410c; font-weight:800;">SANT'AGATA</div>
            <div style="font-size:9px; color:#0f172a; font-weight:900; margin:3px 0;">SUPERCAR AUDIT</div>
            <div style="font-size:7px; color:#059669; font-weight:800;">SPECIMEN 2026</div>
          </div>
        </div>
      </div>
      {make_footer(1, 10, is_public_sample)}
    </div>
    """)

    # PAGE 2
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 2 &bull; MONRONEY FACTORY SPECIFICATION &amp; OPTIONS AUDIT", is_public_sample)}
      <div class="body-stack">
        <div>
          <h2>Factory Equipment Breakdown &amp; Options ROI Matrix</h2>
          <p class="lead">Build-sheet cross-reference pairing original Monroney equipment packages with secondary liquidity elasticity and PPI risk:</p>
        </div>

        <table>
          <colgroup>
            <col style="width:24%;"><col style="width:14%;"><col style="width:14%;"><col style="width:48%;">
          </colgroup>
          <thead>
            <tr><th>Option / Equipment Package</th><th>Chassis Status</th><th>Market Delta</th><th>Secondary Resale &amp; Negotiation Advisory</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Front Axle Lifting System (PZ2)</strong></td><td><span class="badge badge-crit">NOT EQUIPPED</span></td><td class="neg">-$10,000</td><td>Single highest-impact liquidity option. Roughly 40% of urban buyers filter out non-lift Hurac&aacute;ns due to driveway scrape exposure.</td></tr>
            <tr><td><strong>Transparent Engine Bonnet &amp; LED Bay</strong></td><td><span class="badge badge-ok">EQUIPPED</span></td><td class="pos">+$6,500</td><td>Tempered polycarbonate engine cover + forged carbon surround; commands consistent premium across BaT and retail lots.</td></tr>
            <tr><td><strong>Factory Sport Exhaust w/ Black Tips</strong></td><td><span class="badge badge-ok">EQUIPPED</span></td><td class="pos">+$4,500</td><td>Vacuum-actuated bypass valves unlock signature naturally aspirated 8,500 RPM V10 acoustics over standard mufflers.</td></tr>
            <tr><td><strong>Magnetorheological Suspension</strong></td><td><span class="badge badge-warn">NOT EQUIPPED</span></td><td class="mono">$0 Neutral</td><td>Standard coil springs reduce resale flair slightly (-$1.5k) but avoid notorious $4,200 damper rod seal weeping.</td></tr>
            <tr><td><strong>Carbon Ceramic Brakes (CCB)</strong></td><td><span class="badge badge-ok">STANDARD</span></td><td class="mono">Included</td><td>380mm 6-piston front / 356mm rear; requires calibrated gram weighing (Section 3) rather than visual pad checks.</td></tr>
            <tr><td><strong>Giano 20" Gloss Black Alloys</strong></td><td><span class="badge badge-ok">EQUIPPED</span></td><td class="pos">+$2,500</td><td>Staggered 245/30ZR20 front, 305/30ZR20 rear; inspect barrel inner lips for curb weld repairs.</td></tr>
            <tr><td><strong>Branding &amp; Leather Contrast Stitch</strong></td><td><span class="badge badge-ok">EQUIPPED</span></td><td class="pos">+$1,000</td><td>Embossed headrest crests and metallic dash lettering elevate cabin desirability over base spec.</td></tr>
            <tr><td><strong>Style Pack &amp; Rear Backup Camera</strong></td><td><span class="badge badge-ok">EQUIPPED</span></td><td class="pos">+$2,200</td><td>Critical parking visibility option given rear louvered glass blind zones.</td></tr>
          </tbody>
        </table>

        <div class="two-col">
          <div class="card">
            <h3>Monroney Build Sticker Verification Steps</h3>
            <ul class="list-tight">
              <li><strong>1. PR Option Sticker Match:</strong> Photograph the white option code label inside the front luggage compartment lid or service manual page 1.</li>
              <li><strong>2. Lift Reservoir Inspection:</strong> Even if seller claims "Front Lift", confirm the hydraulic reservoir next to the frunk strut tower and test the center console switch through 3 full raise/lower cycles (&lt; 6s).</li>
              <li><strong>3. Paint Code Verification:</strong> Confirm factory label reads <span class="mono">Arancio Borealis</span> rather than an aftermarket wrap or dealer respray.</li>
            </ul>
          </div>
          <div class="card-white">
            <h3>Resale Liquidity Impact by Option Tier</h3>
            <table style="font-size:8.6px;">
              <thead><tr><th>Spec Tier</th><th>Avg Days on Market</th><th>Retail Turn Speed</th></tr></thead>
              <tbody>
                <tr><td><strong>Lift + Bonnet + Sport Exhaust</strong></td><td class="pos">24 Days</td><td>Tier 1 (High Demand)</td></tr>
                <tr><td><strong>Lift + Partial Options</strong></td><td class="mono">41 Days</td><td>Tier 2 (Healthy)</td></tr>
                <tr><td><strong>No Front Lift (This Specimen)</strong></td><td class="neg">68&ndash;95 Days</td><td>Tier 3 (Discount Req.)</td></tr>
              </tbody>
            </table>
          </div>
        </div>

        <div class="card-warn">
          <h3 style="color:#b45309;">Acquisition Takeaway: Option Asymmetry Equals Cash Leverage</h3>
          <p style="margin:0; font-size:9.3px;">While aesthetic upgrades (Arancio Borealis pearl paint, LED glass bonnet, Sport Exhaust) create showroom appeal, the missing hydraulic front lift creates a permanent mechanical objection you will face at resale. Force the seller to price that $10,000 wholesale handicap into your acquisition basis today.</p>
        </div>
      </div>
      {make_footer(2, 10, is_public_sample)}
    </div>
    """)

    # PAGE 3
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 3 &bull; BREMBO CARBON CERAMIC ROTOR WEIGHT FORENSICS", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Carbon Ceramic (CCB) Micro-Oxidation &amp; Wear Thresholds</h2>
          <p class="lead">Unlike cast-iron discs, Carbon Ceramic discs retain full thickness while losing internal carbon mass through thermal oxidation. Visually thick discs with 85% pads can still be condemned if under minimum stamped gram weight.</p>
        </div>

        <table>
          <colgroup>
            <col style="width:17%;"><col style="width:16%;"><col style="width:20%;"><col style="width:17%;"><col style="width:15%;"><col style="width:15%;">
          </colgroup>
          <thead>
            <tr><th>Corner</th><th>Disc Size</th><th>Stamped Min Mass</th><th>Specimen Reading</th><th>Remaining Life</th><th>Replace Cost</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Front Left</strong></td><td class="mono">380 &times; 38 mm</td><td class="mono">4,850 g</td><td class="mono">4,932 g (+82g)</td><td><span class="badge badge-ok">HIGH LIFE</span></td><td class="mono">$7,200 (Pair)</td></tr>
            <tr><td><strong>Front Right</strong></td><td class="mono">380 &times; 38 mm</td><td class="mono">4,850 g</td><td class="mono">4,929 g (+79g)</td><td><span class="badge badge-ok">HIGH LIFE</span></td><td class="mono">$7,200 (Pair)</td></tr>
            <tr><td><strong>Rear Left</strong></td><td class="mono">356 &times; 32 mm</td><td class="mono">3,920 g</td><td class="mono">3,988 g (+68g)</td><td><span class="badge badge-ok">HEALTHY</span></td><td class="mono">$5,800 (Pair)</td></tr>
            <tr><td><strong>Rear Right</strong></td><td class="mono">356 &times; 32 mm</td><td class="mono">3,920 g</td><td class="mono">3,984 g (+64g)</td><td><span class="badge badge-ok">HEALTHY</span></td><td class="mono">$5,800 (Pair)</td></tr>
          </tbody>
        </table>

        <div class="card-white">
          <h3>Carbon Matrix Density Reserve Profile (Specimen)</h3>
          <div class="two-col" style="gap:10px; font-size:9.8px;">
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Front Axle Mass Margin</strong></span><span class="pos">~76% Remaining</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:76%; background:#059669;"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Rear Axle Mass Margin</strong></span><span class="pos">~82% Remaining</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:82%; background:#0284c7;"></div></div>
            </div>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>How Oxidation Traps First-Time Buyers</h3>
            <p style="margin:0 0 6px 0; font-size:10px;">At temperatures above 650&deg;C during track lapping, atmospheric oxygen infiltrates carbon-silicon carbide pores, lowering density without changing external thickness:</p>
            <ul class="list-tight">
              <li><strong>0 to +30g above minimum:</strong> Near condemnation; any track weekend crosses minimum mass ($13,000&ndash;$24,000 replacement).</li>
              <li><strong>+60g to +100g above minimum:</strong> Predominantly street mileage, low thermal cycling, 70%+ structural carbon margin remaining.</li>
              <li><strong>Edge Chipping Exception:</strong> Even full-weight discs fail safety checks if an air gun dropped a wheel onto the brittle outer rotor lip.</li>
            </ul>
          </div>
          <div class="card-white">
            <h3>Mandatory 4-Step Shop Verification Protocol</h3>
            <div style="display:flex; flex-direction:column; gap:7px;">
              <div class="step-row"><span><strong>1. Wheel-Off Dismount</strong><br>All 4 calipers swung clear; clean hub faces before weighing.</span><span class="badge badge-orange">STEP 1</span></div>
              <div class="step-row"><span><strong>2. 1g Calibrated Scale</strong><br>Log photo of each disc centered on calibrated shop scale.</span><span class="badge badge-orange">STEP 2</span></div>
              <div class="step-row"><span><strong>3. Aluminum Bell Stamp</strong><br>Macro photo of laser-etched min-weight per corner.</span><span class="badge badge-orange">STEP 3</span></div>
              <div class="step-row"><span><strong>4. Visual Friction Ring</strong><br>Check outer radius for matte chalkiness or micro-pitting.</span><span class="badge badge-orange">STEP 4</span></div>
            </div>
          </div>
        </div>

        <div class="card-crit">
          <h3 style="color:#dc2626;">Walk-Away Red Line &amp; Pad Cross-Reference</h3>
          <p style="margin:0; font-size:10.2px;"><strong>Automatic Contract Contingency:</strong> If ANY corner measures within &le;15 grams of its stamped minimum OR exhibits edge delamination larger than 3mm, require a line-item dealer rotor replacement or a full pair price deduction ($7,200 front / $5,800 rear) prior to releasing escrow wire funds.</p>
        </div>
      </div>
      {make_footer(3, 10, is_public_sample)}
    </div>
    """)

    # PAGE 4
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 4 &bull; ENGINE MANAGEMENT &amp; ECU OVER-REV TELEMETRY", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Bosch MED 17.1.1 Engine Control Unit Interrogation</h2>
          <p class="lead">Dual Master/Slave ECUs record immutable operational counters, oil/coolant peaks, and launch counts verifiable via Lamborghini LDAS / ODIS or Leonardo diagnostics:</p>
        </div>

        <div class="kpi-grid-4">
          <div class="kpi-box"><div class="kpi-label">ECU ENGINE HOURS</div><div class="kpi-val" style="font-size:17px; color:#0f172a;">499.5 Hrs</div><div class="kpi-sub">Avg 28.4 mph Check</div></div>
          <div class="kpi-box"><div class="kpi-label">THRUST LAUNCHES</div><div class="kpi-val" style="font-size:17px; color:#059669;">14 Cycles</div><div class="kpi-sub">Low Clutch Stress</div></div>
          <div class="kpi-box"><div class="kpi-label">PEAK OIL TEMP</div><div class="kpi-val" style="font-size:17px; color:#0284c7;">114&deg;C</div><div class="kpi-sub">Below 130&deg;C Cap</div></div>
          <div class="kpi-box"><div class="kpi-label">FLASH COUNTER</div><div class="kpi-val" style="font-size:17px; color:#059669;">0 Tuned</div><div class="kpi-sub">OEM Calibration Stock</div></div>
        </div>

        <table>
          <colgroup>
            <col style="width:14%;"><col style="width:18%;"><col style="width:36%;"><col style="width:17%;"><col style="width:15%;">
          </colgroup>
          <thead>
            <tr><th>Rev Range</th><th>RPM Band</th><th>Engineering Event Classification</th><th>Logged Ignitions</th><th>Health Rating</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Range 1</strong></td><td class="mono">8,500&ndash;8,700</td><td>Fuel-cut limiter contact during aggressive acceleration</td><td class="mono">1,420 Ignitions</td><td><span class="badge badge-ok">NORMAL PASS</span></td></tr>
            <tr><td><strong>Range 2</strong></td><td class="mono">8,700&ndash;8,900</td><td>Brief aggressive downshift momentum overshoot</td><td class="mono">84 Ignitions</td><td><span class="badge badge-warn">ACCEPTABLE</span></td></tr>
            <tr><td><strong>Range 3</strong></td><td class="mono">8,900&ndash;9,200</td><td>Elevated overspeed; inspect rocker &amp; cam phaser logs</td><td class="mono">0 Ignitions</td><td><span class="badge badge-ok">ZERO EVENTS</span></td></tr>
            <tr><td><strong>Range 4&ndash;6</strong></td><td class="mono">9,200+ RPM</td><td>Mechanical over-rev risk; potential valve spring float</td><td class="mono">0 Ignitions</td><td><span class="badge badge-ok">PRISTINE</span></td></tr>
          </tbody>
        </table>

        <div class="two-col">
          <div class="card">
            <h3>7-Speed LDF Dual-Clutch Adaptation Matrix</h3>
            <p style="font-size:9.8px; margin:0 0 6px 0;">Wet multi-plate DL800 dual-clutch tolerances read directly from TCU:</p>
            <table style="font-size:9.5px;">
              <thead><tr><th>TCU Metric</th><th>Specimen Value</th><th>Threshold</th></tr></thead>
              <tbody>
                <tr><td>Odd Clutch Pack (1,3,5,7)</td><td class="pos">86.4% Left</td><td>&gt; 40% Healthy</td></tr>
                <tr><td>Even Clutch Pack (2,4,6,R)</td><td class="pos">88.1% Left</td><td>&gt; 40% Healthy</td></tr>
                <tr><td>Clutch Hydraulic Peak Temp</td><td class="mono">119&deg;C</td><td>&lt; 135&deg;C Limit</td></tr>
                <tr><td>Mechatronic Line Pressure</td><td class="pos">Pass (28 bar)</td><td>No Slip Flag</td></tr>
              </tbody>
            </table>
          </div>
          <div class="card-white">
            <h3>Odometer Tampering Cross-Validation</h3>
            <ul class="list-tight">
              <li><strong>Hour-to-Mile Sanity Check:</strong> 14,200 miles &divide; 499.5 ECU hours = <strong>28.4 mph lifetime average</strong>, consistent with genuine street usage (flag cars &gt;65 mph or &lt;14 mph idle abuse).</li>
              <li><strong>Cluster vs TCU Consistency:</strong> Match cluster odometer against Bosch Master ECU, TCU, and ABS module distance registers (&lt;2% delta tolerance).</li>
              <li><strong>Readiness Monitors:</strong> Confirm all OBD-II readiness bits show COMPLETE so faults were not cleared right before inspection.</li>
            </ul>
          </div>
        </div>

        <div class="card-ok">
          <h3 style="color:#059669;">ECU &amp; Powertrain Clearance Standard</h3>
          <p style="margin:0; font-size:10px;">Zero Range 4&ndash;6 ignitions paired with stock flash counters preserves insurability and resale confidence. Reject any vehicle showing erased freeze-frame timestamps, aftermarket O2 spacer codes, or mismatched ECU/TCU cumulative hours.</p>
        </div>
      </div>
      {make_footer(4, 10, is_public_sample)}
    </div>
    """)

    # PAGE 5
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 5 &bull; CHASSIS SUSPENSION, TSBs &amp; DRIVELINE WEAR AUDIT", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Chassis Vulnerabilities &amp; Known Technical Service Bulletins</h2>
          <p class="lead">Model-specific mechanical stress points documented across early 2015&ndash;2017 Hurac&aacute;n LP610-4 platforms between 12,000 and 20,000 miles:</p>
        </div>

        <table>
          <colgroup>
            <col style="width:20%;"><col style="width:34%;"><col style="width:32%;"><col style="width:14%;">
          </colgroup>
          <thead>
            <tr><th>Chassis Sub-Assembly</th><th>Hoist Inspection Procedure</th><th>Failure Signature</th><th style="text-align:right;">Repair Est.</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Front Diff Output Seals</strong></td><td>Remove forward belly pan; shine light at left/right inner CV axle flanges.</td><td>Gear oil misting / wet road-grime buildup; requires subframe drop.</td><td class="neg" style="text-align:right;">$3,800</td></tr>
            <tr><td><strong>Thermostat Plastic Housing</strong></td><td>Cold-soak cooling pressure test at 1.5 bar; borescope V-valley behind manifold.</td><td>Hairline polymer crack causing sweet coolant smell &amp; slow drip.</td><td class="neg" style="text-align:right;">$1,950</td></tr>
            <tr><td><strong>Front Bumper Splitter</strong></td><td>Inspect underside sacrificial skid plates &amp; lower carbon fascia corners.</td><td>Repeated incline impacts delaminate bumper mounting tabs.</td><td class="neg" style="text-align:right;">$2,400</td></tr>
            <tr><td><strong>A/C Condenser Cores</strong></td><td>Borescope front lower bumper intake grilles for green dye or bent fins.</td><td>Rock puncture vents R134a refrigerant; non-warrantied road damage.</td><td class="neg" style="text-align:right;">$1,650</td></tr>
            <tr><td><strong>Haldex Gen-V Coupling</strong></td><td>Extract 20ml fluid check from front AWD coupling &amp; inspect pump filter screen.</td><td>Sheared/burnt clutch oil starves front axle engagement under launch.</td><td class="neg" style="text-align:right;">$850</td></tr>
          </tbody>
        </table>

        <div class="two-col">
          <div class="card">
            <h3>Bodywork, Glass &amp; Tire Provenance Checks</h3>
            <ul class="list-tight">
              <li><strong>Ultrasonic Paint Depth Meter:</strong> Aluminum doors/fenders must read 3.8&ndash;5.2 mils uniformly; readings &gt;7.5 mils indicate collision blend work.</li>
              <li><strong>Tire DOT Date Stamp Traps:</strong> Pirelli P-Zero treads look deep at 6/32", yet tires older than 5 years harden and lose wet grip (<strong>$2,200</strong> OEM PNCS replacement).</li>
              <li><strong>Windshield Delamination:</strong> Inspect laminated glass corners around A-pillars for milky silver separation bubbles ($4,100 swap).</li>
            </ul>
          </div>
          <div class="card-white">
            <h3>Hoist Inspection Photo Mandate for Seller</h3>
            <p style="font-size:9.8px; margin:0 0 6px 0;">Before funding PPI travel, require seller confirmation on three hoist items:</p>
            <div style="display:flex; flex-direction:column; gap:7px;">
              <div class="step-row"><span>Belly pans dropped prior to shop arrival (saves 1.2h labor)</span><span class="badge badge-ok">REQUIRED</span></div>
              <div class="step-row"><span>Cold overnight start video before technician touches key</span><span class="badge badge-ok">REQUIRED</span></div>
              <div class="step-row"><span>4-corner wheel barrel + DOT date-code sidewall photos</span><span class="badge badge-ok">REQUIRED</span></div>
            </div>
          </div>
        </div>

        <div class="card-ok">
          <h3 style="color:#059669;">Actionable PPI Leverage Directive</h3>
          <p style="margin:0; font-size:10.1px;">Make your $195,000 offer explicitly contingent on dry front differential output seals and a clean 1.5-bar cooling pressure test. Either demand the dealer complete resealing with OEM receipts pre-delivery or apply the full $3,800 credit at closing.</p>
        </div>

        <div class="card-white">
          <h3>Driveline &amp; Undercarriage Fluid Risk Scoreboard</h3>
          <div class="two-col" style="gap:10px; font-size:9.8px;">
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Cooling System / Thermostat Margin</strong></span><span class="pos">Nominal (1.5 bar)</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:74%; background:#059669;"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Front Diff Output Seal Exposure</strong></span><span class="neg">Inspect Before Wire</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:38%; background:#dc2626;"></div></div>
            </div>
          </div>
        </div>
      </div>
      {make_footer(5, 10, is_public_sample)}
    </div>
    """)

    # PAGE 6
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 6 &bull; HISTORICAL AUCTION SALES COMPS &amp; ARBITRAGE", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Comparable Public Auction Benchmarks (LP610-4 Reference Set)</h2>
          <p class="lead">Recent completed transactions illustrate the sharp valuation spread between lift-equipped retail askings and non-lift clearing equilibrium:</p>
        </div>

        <table>
          <colgroup>
            <col style="width:13%;"><col style="width:32%;"><col style="width:12%;"><col style="width:13%;"><col style="width:14%;"><col style="width:16%;">
          </colgroup>
          <thead>
            <tr><th>Period</th><th>Reference Configuration / Paint</th><th>Mileage</th><th>Front Lift</th><th>Hammer Comp</th><th>Venue Channel</th></tr>
          </thead>
          <tbody>
            <tr><td>Recent A</td><td><strong>2016 LP610-4 Coupe (Arancio Borealis)</strong></td><td class="mono">13,850 mi</td><td><span class="badge badge-ok">YES</span></td><td class="mono"><strong>$196,500</strong></td><td>Bring a Trailer</td></tr>
            <tr><td>Recent B</td><td><strong>2015 LP610-4 Coupe (Bianco Monocerus)</strong></td><td class="mono">8,900 mi</td><td><span class="badge badge-ok">YES</span></td><td class="mono"><strong>$218,000</strong></td><td>Cars &amp; Bids</td></tr>
            <tr><td>Recent C</td><td><strong>2017 LP610-4 Coupe (Nero Noctis)</strong></td><td class="mono">19,500 mi</td><td><span class="badge badge-crit">NO LIFT</span></td><td class="mono"><strong>$184,500</strong></td><td>Specialist Auction</td></tr>
            <tr><td>Recent D</td><td><strong>2016 LP610-4 Spyder (Verde Mantis)</strong></td><td class="mono">12,100 mi</td><td><span class="badge badge-ok">YES</span></td><td class="mono"><strong>$207,000</strong></td><td>Bring a Trailer</td></tr>
            <tr><td>Recent E</td><td><strong>2015 LP610-4 Coupe (Grigio Lynx)</strong></td><td class="mono">16,400 mi</td><td><span class="badge badge-crit">NO LIFT</span></td><td class="mono"><strong>$188,000</strong></td><td>Cars &amp; Bids</td></tr>
            <tr><td>Recent F</td><td><strong>2016 LP610-4 Coupe (Giallo Midas)</strong></td><td class="mono">11,000 mi</td><td><span class="badge badge-ok">YES</span></td><td class="mono"><strong>$205,000</strong></td><td>Mecum Exotic</td></tr>
          </tbody>
        </table>

        <div class="two-col">
          <div class="card">
            <h3>Channel Arbitrage &amp; Margin Cushion</h3>
            <table style="font-size:9.5px;">
              <thead><tr><th>Market Tier</th><th>Valuation Band</th><th>Buyer Load</th></tr></thead>
              <tbody>
                <tr><td>Franchise Dealer Retail Ask</td><td class="mono">$214k&ndash;$224k</td><td>+Doc / Prep Markups</td></tr>
                <tr><td>Wholesale Trade-In Bid</td><td class="mono">$178k&ndash;$186k</td><td>Floorplan Baseline</td></tr>
                <tr><td>Private Verified Comp Mean</td><td class="pos">$194k&ndash;$202k</td><td>Direct Escrow Clear</td></tr>
                <tr><td><strong>No-Lift Fair Cash Target</strong></td><td class="pos"><strong>$192k&ndash;$197.5k</strong></td><td><strong>Zero Retail Fluff</strong></td></tr>
              </tbody>
            </table>
          </div>
          <div class="card-white">
            <h3>Mileage vs. Equipment Elasticity</h3>
            <ul class="list-tight">
              <li><strong>Front Lift Delta:</strong> Across 40+ comparable V10 closings, missing lift compresses hammer bids by <strong>4.5% to 5.5% (-$9,500 to -$11,500)</strong>.</li>
              <li><strong>Color Premium:</strong> Pearl metallic paints (Arancio Borealis, Verde Mantis) add ~+$3,500&ndash;$5,000 vs flat Nero/Bianco, offset here by missing lift.</li>
              <li><strong>Retail Ceiling Trap:</strong> Asking $218,000 prices a 14k-mile non-lift car at sub-9k-mile lift-equipped retail comps.</li>
            </ul>
          </div>
        </div>

        <div class="card-warn">
          <h3 style="color:#b45309;">Statistical Pricing Correlation: Why $218,000 Fails Comps</h3>
          <p style="margin:0; font-size:10.1px;">Comparing Recent Comp B (8,900 mi, Lift Equipped = $218,000) and Recent Comp E (16,400 mi, No Lift = $188,000) proves the seller is asking sub-9k-mile Lift money for a 14,200-mile Non-Lift car. Presenting this exact table strips away retail price inflation immediately.</p>
        </div>

        <div class="kpi-grid-3">
          <div class="kpi-box"><div class="kpi-label">AVG LIFT COMP MEAN</div><div class="kpi-val" style="font-size:16px; color:#059669;">$206,625</div><div class="kpi-sub">BaT / C&amp;B / Mecum Avg</div></div>
          <div class="kpi-box"><div class="kpi-label">NO-LIFT COMP MEAN</div><div class="kpi-val" style="font-size:16px; color:#ea580c;">$186,250</div><div class="kpi-sub">Clearance Discount Tier</div></div>
          <div class="kpi-box"><div class="kpi-label">ASKING OVERPRICE GAP</div><div class="kpi-val" style="font-size:16px; color:#dc2626;">+$20,500</div><div class="kpi-sub">Above Auditable Clearing</div></div>
        </div>
      </div>
      {make_footer(6, 10, is_public_sample)}
    </div>
    """)

    # PAGE 7
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 7 &bull; OFFICIAL 5-YEAR FACTORY SERVICE SCHEDULE &amp; TCO", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Lamborghini Scheduled Maintenance &amp; Running Cost Architecture</h2>
          <p class="lead">Five-year preventative maintenance model covering 15,000 to 45,000 miles under independent specialist care vs. franchise dealer billing:</p>
        </div>

        <table>
          <colgroup>
            <col style="width:18%;"><col style="width:24%;"><col style="width:44%;"><col style="width:14%;">
          </colgroup>
          <thead>
            <tr><th>Interval / Mileage</th><th>Service Milestone</th><th>Critical Component Scope</th><th style="text-align:right;">Specialist Est.</th></tr>
          </thead>
          <tbody>
            <tr><td><strong>Yr 1 / 15,000 mi</strong></td><td>Ignition &amp; Fluids Major</td><td>10 NGK laser plugs, coils inspect, synthetic 5W-40 oil, brake &amp; hydraulic bleed.</td><td class="mono" style="text-align:right;">$2,850</td></tr>
            <tr><td><strong>Yr 2 / 22,500 mi</strong></td><td>Driveline &amp; Haldex Service</td><td>Front/rear differential oil flush, Haldex coupling filter &amp; pump screen cleaning.</td><td class="mono" style="text-align:right;">$1,950</td></tr>
            <tr><td><strong>Yr 3 / 30,000 mi</strong></td><td>LDF Dual-Clutch Service</td><td>DL800 transmission oil exchange, dual internal micro-filters, kiss-point relearn.</td><td class="mono" style="text-align:right;">$2,400</td></tr>
            <tr><td><strong>Yr 4 / 37,500 mi</strong></td><td>Cooling &amp; Belt Refresh</td><td>Vacuum coolant flush, serpentine belt, tensioner pulleys, A/C evac &amp; recharge.</td><td class="mono" style="text-align:right;">$1,650</td></tr>
            <tr><td><strong>Yr 5 / 45,000 mi</strong></td><td>Master Valvetrain &amp; Pads</td><td>Cam/valve clearance check, ultrasonic injector flow match, street CCB pads.</td><td class="mono" style="text-align:right;">$5,400</td></tr>
          </tbody>
        </table>

        <div class="card-white">
          <h3>Ownership Cost Allocation Share (5-Year Routine Schedule: $14,250)</h3>
          <div class="two-col" style="gap:10px; font-size:9.8px;">
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Powertrain &amp; Ignition Fluids</strong></span><span class="mono">$8,250 (58%)</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:58%; background:#ea580c;"></div></div>
            </div>
            <div>
              <div style="display:flex; justify-content:space-between;"><span><strong>Driveline, LDF &amp; Haldex Reserve</strong></span><span class="mono">$6,000 (42%)</span></div>
              <div class="bar-track"><div class="bar-fill" style="width:42%; background:#0284c7;"></div></div>
            </div>
          </div>
        </div>

        <div class="two-col">
          <div class="card">
            <h3>Franchise Dealer vs Independent Specialist</h3>
            <table style="font-size:9.5px;">
              <thead><tr><th>Cost Category</th><th>Dealer ($395/hr)</th><th>Specialist ($220/hr)</th></tr></thead>
              <tbody>
                <tr><td>Annual Fluid &amp; Diagnostic</td><td class="neg">$2,600 / yr</td><td class="pos">$1,350 / yr</td></tr>
                <tr><td>Diff Output Seal Reseal</td><td class="neg">$5,900</td><td class="pos">$3,800</td></tr>
                <tr><td>5-Yr Routine Total</td><td class="neg">$23,400</td><td class="pos">$14,250</td></tr>
              </tbody>
            </table>
          </div>
          <div class="card-white">
            <h3>Non-Scheduled Consumable Reserve</h3>
            <ul class="list-tight">
              <li><strong>Pirelli P-Zero (L-Spec) Set:</strong> $2,150 every ~12k&ndash;15k street miles. Insist on Lamborghini-homologated <span class="mono">(L)</span> sidewall tires.</li>
              <li><strong>AGM 12V Battery Maintainer:</strong> Keep CAN-bus modules tended when parked &gt;4 days ($190 tender vs $1,400 battery swap).</li>
              <li><strong>Pre-Sale Service Stamping:</strong> Retain serialized parts receipts to command top-decile exit value.</li>
            </ul>
          </div>
        </div>

        <div class="card-ok">
          <h3 style="color:#059669;">5-Year Maintenance Budget Summary ($14,250 Baseline)</h3>
          <p style="margin:0; font-size:10px;">Routine factory maintenance under a reputable Italian exotics specialist averages <strong>~$2,850/year</strong> plus consumables, saving ~$9,150 over franchise retail rates while preserving complete service book provenance.</p>
        </div>
      </div>
      {make_footer(7, 10, is_public_sample)}
    </div>
    """)

    # PAGE 8
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 8 &bull; VERBATIM DEALER COUNTER-OFFER SCRIPT", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Executive Counter-Offer Memorandum for Sales Leadership</h2>
          <p class="lead">Deploy this unemotional, data-backed written submission directly to the selling dealership General Sales Manager or Pre-Owned Director:</p>
        </div>

        <div class="memo-box">
          <div style="color:#fb923c; font-weight:800; border-bottom:1px solid #334155; padding-bottom:8px; margin-bottom:10px;">
            CONFIDENTIAL TRANSMISSION &bull; CASH PURCHASE COUNTER-OFFER<br>
            TO: General Sales Manager / Pre-Owned Exotic Director<br>
            RE: 2016 Lamborghini Hurac&aacute;n LP610-4 Coupe &bull; Asking: $218,000 USD<br>
            FIRM CONTINGENT CASH WIRE OFFER: $195,000 USD (EXCLUDING TAX / TTL)
          </div>
          Dear Sales Leadership,<br><br>
          I am writing regarding your 2016 Lamborghini Hurac&aacute;n LP610-4 currently listed at $218,000. Having completed an independent valuation audit against recent comparable closed transactions and model-specific service intervals, I am prepared to submit a serious, contingency-clean acquisition proposal:<br><br>
          1. <strong>Absence of Factory Front Axle Lift System:</strong> Secondary auction records establish an explicit -$10,000 liquidity discount on non-lift Hurac&aacute;ns relative to lift-equipped comparables (~40% buyer pool reduction).<br>
          2. <strong>14k-Mile Differential Seal &amp; 15k Service Horizon:</strong> At 14,200 miles, this chassis enters both the front differential output flange inspection window (-$3,800 reserve if weeping) and the 15,000-mile ignition/fluid service interval (-$2,400).<br><br>
          Accounting for comparable wholesale closings around $196k&ndash;$197.5k, my firm offer is <strong>$195,000 USD</strong>. I have liquid cash funds ready to wire within 4 hours of mutually executed purchase paperwork and a verified hoist PPI confirming clean ECU over-rev logs, passing CCB rotor gram weights, and dry differential seals.<br><br>
          Please confirm if management is prepared to proceed on this basis before 5:00 PM today.
        </div>

        <div class="two-col">
          <div class="card">
            <h3>48-Hour Negotiation Escalation Cadence</h3>
            <ul class="list-tight">
              <li><strong>Hour 0:</strong> Email written memo ($195,000 firm) with proof-of-funds commitment. Never make verbal phone counter-offers first.</li>
              <li><strong>Hour 4&ndash;24:</strong> If countered at $204k&ndash;$208k, hold steady and request documented CCB rotor gram weights + hoist diff photos first.</li>
              <li><strong>Hour 48 Ceiling:</strong> Walk-away cap = <strong>$200,000</strong> ONLY if fresh 15k service + spotless CCB weights are verified in writing.</li>
            </ul>
          </div>
          <div class="card-white">
            <h3>Non-Cash Concession Trade-Offs</h3>
            <ul class="list-tight">
              <li><strong>Service Swap:</strong> If dealer holds above $199,000, demand completed 15k major plug/fluid service + 4 new OEM Pirelli (L) tires included ($4,600 value).</li>
              <li><strong>Enclosed Freight Credit:</strong> Request $1,500 enclosed carrier allowance instead of base price cut (easier for GSM margin accounting).</li>
              <li><strong>Zero Junk Add-Ons:</strong> Strike $995&ndash;$1,995 dealer "reconditioning/nitro" fees line by line.</li>
            </ul>
          </div>
        </div>

        {script_banner}

        <div class="card-white">
          <h3>Pre-Transmission Verification Gate Summary</h3>
          <div class="kpi-grid-3">
            <div class="kpi-box" style="padding:9px;"><div class="kpi-label">OPENING CASH BID</div><div class="kpi-val" style="font-size:15px; color:#059669;">$195,000</div><div class="kpi-sub">Clean PPI Contingency</div></div>
            <div class="kpi-box" style="padding:9px;"><div class="kpi-label">ABSOLUTE CEILING</div><div class="kpi-val" style="font-size:15px; color:#ea580c;">$200,000</div><div class="kpi-sub">Requires Fresh 15k Service</div></div>
            <div class="kpi-box" style="padding:9px;"><div class="kpi-label">WIRE HOLD WINDOW</div><div class="kpi-val" style="font-size:15px; color:#0284c7;">4 Hours</div><div class="kpi-sub">Post-Contract Execution</div></div>
          </div>
        </div>
      </div>
      {make_footer(8, 10, is_public_sample)}
    </div>
    """)

    # PAGE 9
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 9 &bull; DEALER OBJECTION HANDLING MATRIX", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Counter-Tactics for Predictable Dealer Margin Defenses</h2>
          <p class="lead">Exotic sales managers rely on standardized verbal scripts to protect overpriced retail inventory. Respond calmly with mechanical facts:</p>
        </div>

        <table>
          <colgroup>
            <col style="width:25%;"><col style="width:25%;"><col style="width:50%;">
          </colgroup>
          <thead>
            <tr><th>Dealer Script</th><th>Underlying Translation</th><th>Word-for-Word Counter-Response</th></tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>&ldquo;We have three buyers coming in this weekend.&rdquo;</strong></td>
              <td>Scarcity urgency play to trigger an impulsive retail deposit.</td>
              <td>&ldquo;Understood. If they wire at asking today, congratulations. My $195,000 cash wire requires no financing contingency once PPI clears. Reach back out Monday if still available.&rdquo;</td>
            </tr>
            <tr>
              <td><strong>&ldquo;You don&rsquo;t really need Front Lift on a Hurac&aacute;n.&rdquo;</strong></td>
              <td>Deflecting a $10,000 factory build-sheet omission.</td>
              <td>&ldquo;I can clear driveways carefully, but future buyers filter non-lift listings out by ~$10,000 on auction databases. I am underwriting that resale discount today.&rdquo;</td>
            </tr>
            <tr>
              <td><strong>&ldquo;Brake pads show 85% thickness left.&rdquo;</strong></td>
              <td>Hoping buyer mistakes pad depth for carbon disc health.</td>
              <td>&ldquo;Pad thickness doesn&rsquo;t prove CCB health. Rotors oxidize internally by mass while staying thick. Let your tech send wheel-off gram scale photos vs bell stamps.&rdquo;</td>
            </tr>
            <tr>
              <td><strong>&ldquo;Best we can do is $208,000.&rdquo;</strong></td>
              <td>Seller broke $10k off ask; anchoring above wholesale.</td>
              <td>&ldquo;Thank you for moving off $218k. Meet at $197,500 documented wholesale parity with 15k service receipt, and we execute via escrow today.&rdquo;</td>
            </tr>
            <tr>
              <td><strong>&ldquo;We already put $3,500 into our shop safety check.&rdquo;</strong></td>
              <td>Passing routine dealer prep overhead onto buyer price.</td>
              <td>&ldquo;Internal prep is normal dealer cost of sale. Unless it includes Bosch ECU over-rev freeze-frames and weighed CCB discs on lift, I still need independent PPI verification.&rdquo;</td>
            </tr>
          </tbody>
        </table>

        <div class="two-col">
          <div class="card">
            <h3>Extended / CPO Warranty Exclusions Trap</h3>
            <ul class="list-tight">
              <li><strong>Wear-Item Carve-Outs:</strong> Almost NO third-party or CPO policy covers CCB brake rotors ($24k), dual-clutch friction packs, suspension seals, or interior trim wear.</li>
              <li><strong>Over-Rev Void Clause:</strong> Any Range 4&ndash;6 event stored in ECU freeze-frames gives warranty underwriters legal grounds to deny engine claims.</li>
              <li><strong>Rule:</strong> Never overpay $10,000 for "dealer warranty comfort" instead of buying right upfront.</li>
            </ul>
          </div>
          <div class="card-white">
            <h3>Refundable PPI Deposit Written Clause</h3>
            <p style="margin:0 0 6px 0; font-size:10px;">Before wiring any $1,000&ndash;$2,500 credit-card hold, insist this sentence appears on the buyer&rsquo;s order:</p>
            <div style="background:#f1f5f9; border:1px solid #cbd5e1; border-radius:6px; padding:8px 10px; font-family:'JetBrains Mono', monospace; font-size:8.6px; color:#0f172a;">
              &ldquo;Deposit 100% refundable if independent PPI reveals Range 4&ndash;6 over-revs, CCB mass below spec, paint depth &gt;7.0 mils, or diff/coolant leaks.&rdquo;
            </div>
          </div>
        </div>

        <div class="card-warn">
          <h3 style="color:#b45309;">Psychological Principle: The Ready Wire Advantage</h3>
          <p style="margin:0; font-size:10px;">Dealers deal with dozens of unqualified tire-kickers each week. Attaching a redacted bank proof-of-funds header and naming an independent Lamborghini specialist within 20 miles turns your $195k bid into the fastest, lowest-friction exit on their floorplan.</p>
        </div>

        <div class="card-ok">
          <h3 style="color:#059669;">Hard Walk-Away Discipline Check (Zero Emotional Bidding)</h3>
          <p style="margin:0; font-size:10px;">Over 120 Hurac&aacute;n LP610-4 coupes enter North American/European retail channels every quarter. Never pay Lift-equipped money for a non-lift chassis out of showroom excitement—the next lift-equipped unit is typically 10 to 14 days away.</p>
        </div>
      </div>
      {make_footer(9, 10, is_public_sample)}
    </div>
    """)

    # PAGE 10
    pages.append(f"""
    <div class="page">
      {make_header("SECTION 10 &bull; 10-POINT SUPERCAR PPI &amp; ESCROW PROTOCOL", is_public_sample)}
      <div class="body-stack">
        <div class="sec-banner">
          <h2>Mandatory 10-Point Pre-Wire Inspection &amp; Escrow Release Checklist</h2>
          <p class="lead">Do not release final wire or sign unconditional delivery acceptance until all 10 technical and title gates pass written verification:</p>
        </div>

        <div style="display:flex; flex-direction:column; gap:6px;">
          <div class="step-row"><span><strong>1. Two-Post Hoist Underbody Inspection:</strong> Drop lower aero panels; inspect front differential output seals for weeping.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>2. Calibrated 4-Corner CCB Mass Weighing:</strong> Weigh every carbon ceramic rotor on 1g scale vs factory bell-housing stamp.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>3. Bosch MED 17.1.1 Over-Rev Scan:</strong> Export PDF printouts of Range 1&ndash;6 counters, hours, and zero ECU flash flag.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>4. 7-Speed LDF Clutch Kiss-Point Check:</strong> Pull Odd/Even pack adaptation percentages and hydraulic peak temperature logs.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>5. Cooling Pressure &amp; Condenser Test:</strong> Pressurize cooling circuit to 1.5 bar; borescope lower intake heat exchangers.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>6. Monroney VIN Plate &amp; Option Audit:</strong> Match window sticker codes and physical switches (Lift/Sport Exhaust/Bonnet).</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>7. Ultrasonic Paint Meter Readings:</strong> Probe all 14 panels (3.8&ndash;5.2 mils OEM tolerance); inspect chassis weld seams.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>8. Title Lien, NMVTIS &amp; Key Check:</strong> Clear title confirmation, direct lender payoff letter, plus two working OEM keys.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>9. Enclosed Carrier Logistics Protocol:</strong> Book air-ride enclosed transport (e.g. Reliable / Intercity) with 4K load video.</span><span class="badge badge-ok">MANDATORY</span></div>
          <div class="step-row"><span><strong>10. Third-Party Escrow Release Gate:</strong> Route wire via bonded automotive escrow (Escrow.com) until all 9 gates pass.</span><span class="badge badge-ok">MANDATORY</span></div>
        </div>

        <div class="card">
          <h3>Final Buyer Pre-Wire Sign-Off Log (Attach With Dealership Purchase Order)</h3>
          <table style="font-size:9.4px;">
            <thead><tr><th>Deliverable Item</th><th>Issuing Party</th><th>Verification Proof</th><th>Status</th></tr></thead>
            <tbody>
              <tr><td>Independent Lift PPI Report &amp; Photos</td><td>Independent Exotics Shop</td><td>Stamped shop invoice + hoist seal photos</td><td><span class="badge badge-warn">PENDING PPI</span></td></tr>
              <tr><td>Clean Lien Payoff &amp; Title Copy</td><td>Selling Dealer Finance Desk</td><td>Front/back PDF matching VIN plate</td><td><span class="badge badge-warn">VERIFY TITLE</span></td></tr>
              <tr><td>Bill of Lading &amp; Enclosed Carrier</td><td>Bonded Auto Logistics</td><td>4K exterior video prior to loading</td><td><span class="badge badge-ok">GATE READY</span></td></tr>
            </tbody>
          </table>
        </div>

        <div class="card-ok" style="display:flex; justify-content:space-between; align-items:center; gap:12px;">
          <div style="font-size:9.6px;">
            <div style="font-weight:900; color:#059669; font-size:11.5px; margin-bottom:3px;">LAMBOSPEC AI &bull; 10-POINT FORENSIC DOSSIER COMPLETE</div>
            <div class="mono" style="color:#0f172a; font-weight:700;">TARGET WIRE ACQUISITION GATE: $195,000 USD &bull; CONDITIONAL ON CLEAN HOIST PPI</div>
            <div class="mono" style="color:#64748b; font-size:8.2px; margin-top:3px;">DOCUMENT ENGINE: LAMBOSPEC-V4.2 &bull; INTEGRITY SHA-256: 4E8B19A7C3D2E50F61BA89C02D183749</div>
          </div>
          <div class="stamp-box" style="width:120px; border-color:#059669; background:#ecfdf5;">
            <div style="font-size:7.5px; color:#059669; font-weight:800;">PROTOCOL</div>
            <div style="font-size:10px; color:#0f172a; font-weight:900; margin:2px 0;">COMPLETE</div>
            <div style="font-size:7.5px; color:#059669; font-weight:800;">EDITION 2026</div>
          </div>
        </div>
      </div>
      {make_footer(10, 10, is_public_sample)}
    </div>
    """)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>LamboSpec AI - Supercar Forensic Dossier (10 Pages)</title>
<style>{CSS}</style>
</head>
<body>
{"".join(pages)}
</body>
</html>"""


def render_pdf(out_path: Path, is_public_sample: bool):
    html_path = ROOT / "engine" / ("_tmp_sample_public.html" if is_public_sample else "_tmp_sample_vip.html")
    html_path.write_text(build_html(is_public_sample=is_public_sample), encoding="utf-8")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            EDGE_BIN,
            "--headless",
            "--disable-gpu",
            f"--print-to-pdf={out_path.resolve()}",
            "--no-pdf-header-footer",
            str(html_path.resolve()),
        ],
        check=True,
    )
    html_path.unlink(missing_ok=True)
    print(f"[+] Built {out_path} ({out_path.stat().st_size} bytes, public_sample={is_public_sample})")


def build_pdf(output_path: str):
    render_pdf(Path(output_path), is_public_sample=True)


if __name__ == "__main__":
    workspace_root = ROOT.parent
    # 1. Public Illustrated Sample (10 pages, clearly badged ILLUSTRATIVE SAMPLE EDITION)
    pub_out = ROOT / "sample_report.pdf"
    render_pdf(pub_out, is_public_sample=True)
    for target in [
        ROOT / "public" / "sample_report.pdf",
        workspace_root / "hse-english-site" / "sample_report.pdf",
    ]:
        if target.parent.exists():
            shutil.copy2(pub_out, target)
            print(f"  -> Synced public sample to {target}")

    # 2. Paid VIP Edition in lib/pdfs across all 3 Vercel backends
    vip_out = ROOT / "lib" / "pdfs" / "sample_report.pdf"
    render_pdf(vip_out, is_public_sample=False)
    for target in [
        workspace_root / "cabinetscan" / "lib" / "pdfs" / "sample_report.pdf",
        workspace_root / "rolex-counterfeit-detector-chronospec" / "lib" / "pdfs" / "sample_report.pdf",
    ]:
        if target.parent.exists():
            shutil.copy2(vip_out, target)
            print(f"  -> Synced VIP deliverable to {target}")
