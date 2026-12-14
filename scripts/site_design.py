#!/usr/bin/env python3
"""Stripe Docs + Cloudflare Security visual design system for QNX-TrustBoundary."""
from __future__ import annotations

REPO_URL = "https://github.com/Mohamed-529/QNX-TrustBoundary"
RELEASE_URL = f"{REPO_URL}/releases/tag/v1.1.0"
UPSTREAM_PR_URL = "https://github.com/qnx/codelabs/pull/152"

BRAND_MARK_SVG = (
    '<svg class="brand-mark" width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden="true">'
    '<rect x="1" y="1" width="26" height="26" rx="6" fill="#172B4D"/>'
    '<path d="M6.5 20.5V7.5L14 20.5V7.5H21.5" stroke="#FFFFFF" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>'
    '<path d="M14 20.5H21.5" stroke="#FFFFFF" stroke-width="2.3" stroke-linecap="round"/>'
    '<path d="M14 14H20.2" stroke="#F48120" stroke-width="2.3" stroke-linecap="round"/>'
    '</svg>'
)

HERO_ARCH_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 330" role="img" aria-labelledby="hero-arch-title hero-arch-desc">
  <title id="hero-arch-title">QNX 8.0 Two-Layer Trust Boundary Architecture</title>
  <desc id="hero-arch-desc">Technical flow showing Guest (UID 1001), Observer (UID 1002), and Operator (UID 1003) crossing Layer 1 Device Access Boundary (secpol_resmgr_attach) and Layer 2 Command Authorization Boundary (ConnectClientInfoExt and ocb->ioflag) to reach the /dev/trustlab mock resource manager.</desc>
  <defs>
    <marker id="arr-ok" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#16845B"/>
    </marker>
    <marker id="arr-deny" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#C63D45"/>
    </marker>
    <marker id="arr-ink" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1.5 L 8.5 5 L 0 8.5 z" fill="#526174"/>
    </marker>
  </defs>

  <!-- Technical Canvas -->
  <rect x="0.5" y="0.5" width="639" height="329" rx="8" fill="#F0F3F7" stroke="#E2E7EF"/>
  <!-- Subtle grid dots -->
  <g fill="#CBD5E1" opacity="0.55">
    <circle cx="20" cy="20" r="1"/><circle cx="60" cy="20" r="1"/><circle cx="100" cy="20" r="1"/><circle cx="140" cy="20" r="1"/>
    <circle cx="180" cy="20" r="1"/><circle cx="220" cy="20" r="1"/><circle cx="260" cy="20" r="1"/><circle cx="300" cy="20" r="1"/>
    <circle cx="340" cy="20" r="1"/><circle cx="380" cy="20" r="1"/><circle cx="420" cy="20" r="1"/><circle cx="460" cy="20" r="1"/>
    <circle cx="500" cy="20" r="1"/><circle cx="540" cy="20" r="1"/><circle cx="580" cy="20" r="1"/><circle cx="620" cy="20" r="1"/>
  </g>

  <!-- Column Headers -->
  <text x="20" y="28" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#526174" letter-spacing="0.08em">CLIENTS</text>
  <text x="164" y="28" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#C25E00" letter-spacing="0.08em">LAYER 1 · DEVICE ACCESS</text>
  <text x="336" y="28" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#4F46E5" letter-spacing="0.08em">LAYER 2 · COMMAND AUTH</text>
  <text x="514" y="28" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#172B4D" letter-spacing="0.08em">RESOURCE MGR</text>

  <!-- Boundary 1 Frame (Cloudflare Security Accent) -->
  <rect x="160" y="38" width="142" height="248" rx="7" fill="#FFFFFF" stroke="#F48120" stroke-width="1.5"/>
  <rect x="160" y="38" width="142" height="28" rx="7" fill="#FFF7ED"/>
  <line x1="160" y1="66" x2="302" y2="66" stroke="#FCD9B6"/>
  <text x="231" y="56" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10" font-weight="600" fill="#9A3412">secpol_resmgr_attach()</text>

  <!-- Boundary 2 Frame (Stripe Indigo Accent) -->
  <rect x="332" y="38" width="152" height="248" rx="7" fill="#FFFFFF" stroke="#635BDB" stroke-width="1.5"/>
  <rect x="332" y="38" width="152" height="28" rx="7" fill="#F4F3FF"/>
  <line x1="332" y1="66" x2="484" y2="66" stroke="#DDD6FE"/>
  <text x="408" y="56" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10" font-weight="600" fill="#3730A3">ConnectClientInfoExt()</text>

  <!-- Resource Manager Box -->
  <rect x="512" y="38" width="112" height="248" rx="7" fill="#FFFFFF" stroke="#172B4D" stroke-width="1.5"/>
  <rect x="512" y="38" width="112" height="28" rx="7" fill="#172B4D"/>
  <text x="568" y="56" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="10.5" font-weight="600" fill="#FFFFFF">/dev/trustlab</text>

  <!-- Inside Boundary 1 checks -->
  <rect x="172" y="84" width="118" height="44" rx="5" fill="#FEF2F2" stroke="#FECACA"/>
  <text x="231" y="102" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10.5" font-weight="700" fill="#991B1B">DENY open()</text>
  <text x="231" y="118" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" fill="#C63D45">EACCES (13)</text>

  <rect x="172" y="148" width="118" height="46" rx="5" fill="#F7F8FA" stroke="#E2E7EF"/>
  <text x="231" y="167" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10.5" font-weight="600" fill="#172B4D">O_RDONLY OK</text>
  <text x="231" y="182" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9" fill="#526174">group 1002 r--</text>

  <rect x="172" y="216" width="118" height="46" rx="5" fill="#ECFDF5" stroke="#A7F3D0"/>
  <text x="231" y="235" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10.5" font-weight="600" fill="#065F46">O_RDWR OK</text>
  <text x="231" y="250" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9" fill="#16845B">owner 1003 rw-</text>

  <!-- Inside Boundary 2 checks -->
  <rect x="344" y="84" width="128" height="44" rx="5" fill="#F7F8FA" stroke="#E2E7EF"/>
  <text x="408" y="102" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="600" fill="#526174">Not reached</text>
  <text x="408" y="117" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9" fill="#526174">blocked at Layer 1</text>

  <rect x="344" y="148" width="128" height="46" rx="5" fill="#FEF2F2" stroke="#FECACA"/>
  <text x="408" y="165" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#172B4D">TELEMETRY OK</text>
  <text x="408" y="181" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9" fill="#C63D45">CONTROL &#8594; EBADF</text>

  <rect x="344" y="216" width="128" height="46" rx="5" fill="#ECFDF5" stroke="#A7F3D0"/>
  <text x="408" y="233" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="10" font-weight="700" fill="#065F46">euid=1003 + WR</text>
  <text x="408" y="249" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9" fill="#16845B">+ RPM bounds OK</text>

  <!-- Inside Resource Manager -->
  <rect x="524" y="148" width="88" height="46" rx="5" fill="#F7F8FA" stroke="#E2E7EF"/>
  <text x="568" y="168" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" font-weight="600" fill="#172B4D">TELEMETRY</text>
  <text x="568" y="183" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="9" fill="#16845B">Read-only</text>

  <rect x="524" y="216" width="88" height="46" rx="5" fill="#ECFDF5" stroke="#A7F3D0"/>
  <text x="568" y="236" text-anchor="middle" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" font-weight="600" fill="#065F46">CONTROL</text>
  <text x="568" y="251" text-anchor="middle" font-family="Inter,system-ui,sans-serif" font-size="9" fill="#16845B">Mutate state</text>

  <!-- Client Nodes -->
  <rect x="16" y="84" width="112" height="44" rx="6" fill="#FFFFFF" stroke="#E2E7EF" stroke-width="1.2"/>
  <circle cx="30" cy="100" r="4" fill="#C63D45"/>
  <text x="40" y="103" font-family="Inter,system-ui,sans-serif" font-size="11.5" font-weight="700" fill="#172B4D">Guest</text>
  <text x="40" y="118" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" fill="#526174">UID 1001</text>

  <rect x="16" y="148" width="112" height="46" rx="6" fill="#FFFFFF" stroke="#E2E7EF" stroke-width="1.2"/>
  <circle cx="30" cy="165" r="4" fill="#B7791F"/>
  <text x="40" y="168" font-family="Inter,system-ui,sans-serif" font-size="11.5" font-weight="700" fill="#172B4D">Observer</text>
  <text x="40" y="183" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" fill="#526174">UID 1002</text>

  <rect x="16" y="216" width="112" height="46" rx="6" fill="#FFFFFF" stroke="#E2E7EF" stroke-width="1.2"/>
  <circle cx="30" cy="233" r="4" fill="#16845B"/>
  <text x="40" y="236" font-family="Inter,system-ui,sans-serif" font-size="11.5" font-weight="700" fill="#172B4D">Operator</text>
  <text x="40" y="251" font-family="JetBrains Mono,ui-monospace,monospace" font-size="9.5" fill="#526174">UID 1003</text>

  <!-- Arrows -->
  <line x1="128" y1="106" x2="168" y2="106" stroke="#C63D45" stroke-width="1.6" marker-end="url(#arr-deny)"/>
  <line x1="128" y1="171" x2="168" y2="171" stroke="#526174" stroke-width="1.6" marker-end="url(#arr-ink)"/>
  <line x1="290" y1="171" x2="340" y2="171" stroke="#526174" stroke-width="1.6" marker-end="url(#arr-ink)"/>
  <line x1="472" y1="165" x2="520" y2="165" stroke="#16845B" stroke-width="1.6" marker-end="url(#arr-ok)"/>
  <line x1="128" y1="239" x2="168" y2="239" stroke="#16845B" stroke-width="1.6" marker-end="url(#arr-ok)"/>
  <line x1="290" y1="239" x2="340" y2="239" stroke="#16845B" stroke-width="1.6" marker-end="url(#arr-ok)"/>
  <line x1="472" y1="239" x2="520" y2="239" stroke="#16845B" stroke-width="1.6" marker-end="url(#arr-ok)"/>

  <!-- Footer legend -->
  <text x="20" y="311" font-family="Inter,system-ui,sans-serif" font-size="10" fill="#526174">Stage C Hardened Flow · Verified on native QNX 8.0.0 (x86_64 QEMU/KVM)</text>
  <circle cx="445" cy="307" r="3.5" fill="#16845B"/><text x="453" y="311" font-family="Inter,system-ui,sans-serif" font-size="10" fill="#526174">Allowed</text>
  <circle cx="508" cy="307" r="3.5" fill="#C63D45"/><text x="516" y="311" font-family="Inter,system-ui,sans-serif" font-size="10" fill="#526174">Denied</text>
  <circle cx="566" cy="307" r="3.5" fill="#F48120"/><text x="574" y="311" font-family="Inter,system-ui,sans-serif" font-size="10" fill="#526174">Boundary</text>
</svg>
"""

MODULE_META = [
    {
        "short": "Module 0: Discover",
        "apis": ["resmgr_attach()", "io_devctl()", "secpol_resmgr_attach()", "ConnectClientInfoExt()"],
        "sources": [("include/trustlab_protocol.h", f"{REPO_URL}/blob/main/include/trustlab_protocol.h")],
    },
    {
        "short": "Module 1: Build",
        "apis": ["resmgr_attach()", "iofunc_attr_init()", "dispatch_create()", "message_attach()"],
        "sources": [
            ("src/stage_a_legacy.c", f"{REPO_URL}/blob/main/src/stage_a_legacy.c"),
            ("clients/trustlab_client.c", f"{REPO_URL}/blob/main/clients/trustlab_client.c"),
        ],
    },
    {
        "short": "Module 2: Break",
        "apis": ["open(O_RDONLY)", "devctl()", "DCMD_TRUSTLAB_CONTROL"],
        "sources": [
            ("src/stage_a_legacy.c", f"{REPO_URL}/blob/main/src/stage_a_legacy.c"),
            ("evidence/verification_results.json", f"{REPO_URL}/blob/main/evidence/verification_results.json"),
        ],
    },
    {
        "short": "Module 3: Migrate",
        "apis": ["secpol_open()", "secpol_resmgr_attach()", "secpolcompile"],
        "sources": [
            ("src/stage_b_policy.c", f"{REPO_URL}/blob/main/src/stage_b_policy.c"),
            ("policies/trustlab.secpol", f"{REPO_URL}/blob/main/policies/trustlab.secpol"),
        ],
    },
    {
        "short": "Module 4: Secure",
        "apis": ["ConnectClientInfoExt()", "ClientInfoExtFree()", "ocb->ioflag", "_IO_FLAG_WR"],
        "sources": [
            ("src/stage_c_hardened.c", f"{REPO_URL}/blob/main/src/stage_c_hardened.c"),
            ("src/trustlab_auth.c", f"{REPO_URL}/blob/main/src/trustlab_auth.c"),
        ],
    },
    {
        "short": "Module 5: Verify",
        "apis": ["on -u 1001:1001", "on -u 1002:1002", "on -u 1003:1003", "EACCES / EBADF / EINVAL"],
        "sources": [
            ("tests/run_verification_suite.py", f"{REPO_URL}/blob/main/tests/run_verification_suite.py"),
            ("tests/run_security_mutations.py", f"{REPO_URL}/blob/main/tests/run_security_mutations.py"),
        ],
    },
    {
        "short": "Module 6: Challenge",
        "apis": ["DCMD_TRUSTLAB_RESET", "ConnectClientInfoExt()", "_IO_FLAG_WR"],
        "sources": [
            ("challenge/solution/", f"{REPO_URL}/tree/main/challenge/solution"),
            ("tests/run_challenge_tests.py", f"{REPO_URL}/blob/main/tests/run_challenge_tests.py"),
        ],
    },
    {
        "short": "Module 7: Reuse",
        "apis": ["secpol_resmgr_attach()", "ConnectClientInfoExt()", "ClockCycles()"],
        "sources": [
            ("template/", f"{REPO_URL}/tree/main/template"),
            ("adaptations/industrial_plc/", f"{REPO_URL}/tree/main/adaptations/industrial_plc"),
        ],
    },
]


def render_topbar(active: str, show_menu: bool = False) -> str:
    menu_btn = (
        '<button type="button" class="mobile-menu-btn" id="menu-toggle" aria-expanded="false" '
        'aria-controls="step-nav" aria-label="Toggle module navigation">'
        '<svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true">'
        '<path d="M2 4h12M2 8h12M2 12h12" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/>'
        '</svg><span>Modules</span></button>'
        if show_menu else ""
    )
    return f"""  <header class="site-header">
    <div class="header-inner">
      <div class="header-left">
        {menu_btn}
        <a class="brand-link" href="index.html">
          {BRAND_MARK_SVG}
          <span class="brand-name">Naive End</span>
        </a>
        <span class="version-pill">v1.1.0</span>
      </div>
      <nav class="primary-nav" aria-label="Primary navigation">
        <a href="index.html" {'aria-current="page"' if active == 'index' else ''}>Codelab</a>
        <a href="playground.html" {'aria-current="page"' if active == 'playground' else ''}>Playground</a>
        <a href="judge-walkthrough.html" {'aria-current="page"' if active == 'judge' else ''}>Evidence</a>
        <a href="{REPO_URL}" target="_blank" rel="noopener noreferrer">GitHub &#8599;</a>
      </nav>
    </div>
  </header>"""


DESIGN_CSS = """/* QNX-TrustBoundary Design System — Light-First Editorial Security Platform */
:root {
  --bg-primary: #FFFFFF;
  --bg-secondary: #F7F8FA;
  --bg-canvas: #F0F3F7;
  --text-primary: #172B4D;
  --text-secondary: #526174;
  --accent-primary: #635BDB;
  --accent-primary-hover: #4F46E5;
  --accent-primary-soft: #F4F3FF;
  --accent-security: #F48120;
  --accent-security-soft: #FFF7ED;
  --status-ok: #16845B;
  --status-ok-bg: #ECFDF5;
  --status-ok-border: #A7F3D0;
  --status-warn: #B7791F;
  --status-warn-bg: #FEFCE8;
  --status-warn-border: #FDE68A;
  --status-deny: #C63D45;
  --status-deny-bg: #FEF2F2;
  --status-deny-border: #FECACA;
  --border: #E2E7EF;
  --border-strong: #CBD5E1;
  --code-bg: #101828;
  --code-head: #1D2939;
  --code-ink: #E4E7EC;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --font-mono: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 10px;
  --shadow-xs: 0 1px 2px rgba(23, 43, 77, 0.04);
  --shadow-sm: 0 1px 3px rgba(23, 43, 77, 0.06), 0 1px 2px rgba(23, 43, 77, 0.04);
}

*, *::before, *::after { box-sizing: border-box; }
html { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) {
  html, * { scroll-behavior: auto !important; transition: none !important; animation: none !important; }
}

body {
  margin: 0;
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.65;
  color: var(--text-primary);
  background: var(--bg-primary);
  -webkit-font-smoothing: antialiased;
  overflow-x: hidden;
}

a { color: var(--accent-primary); text-decoration: none; }
a:hover { text-decoration: underline; }
a:focus-visible, button:focus-visible, select:focus-visible, input:focus-visible {
  outline: 2px solid var(--accent-primary);
  outline-offset: 2px;
}

.skip-link {
  position: absolute;
  left: -9999px;
  top: 0;
  background: var(--text-primary);
  color: #FFFFFF;
  padding: 8px 16px;
  font-size: 13px;
  font-weight: 600;
  z-index: 200;
}
.skip-link:focus { left: 16px; top: 12px; border-radius: var(--radius-sm); }

/* ---------- Sticky Header ---------- */
.site-header {
  position: sticky;
  top: 0;
  z-index: 100;
  background: rgba(255, 255, 255, 0.96);
  border-bottom: 1px solid var(--border);
  backdrop-filter: blur(8px);
}
.header-inner {
  max-width: 1440px;
  margin: 0 auto;
  height: 60px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}
.header-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  color: var(--text-primary);
  font-weight: 700;
  font-size: 15px;
  letter-spacing: -0.015em;
  text-decoration: none;
}
.brand-link:hover { text-decoration: none; }
.brand-mark { flex-shrink: 0; }
.version-pill {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  color: var(--text-secondary);
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: 999px;
  padding: 2px 8px;
}
.primary-nav { display: flex; align-items: center; gap: 4px; }
.primary-nav a {
  color: var(--text-secondary);
  font-size: 13.5px;
  font-weight: 500;
  padding: 8px 12px;
  border-radius: var(--radius-sm);
  position: relative;
  text-decoration: none;
  white-space: nowrap;
}
.primary-nav a:hover { color: var(--text-primary); background: var(--bg-secondary); text-decoration: none; }
.primary-nav a[aria-current="page"] {
  color: var(--accent-primary);
  font-weight: 600;
  background: var(--accent-primary-soft);
}
.mobile-menu-btn {
  display: none;
  align-items: center;
  gap: 6px;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  color: var(--text-primary);
  font-family: var(--font-sans);
  font-size: 13px;
  font-weight: 600;
  padding: 6px 10px;
  border-radius: var(--radius-sm);
  cursor: pointer;
}

/* ---------- Buttons & Badges ---------- */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  font-family: var(--font-sans);
  font-size: 14px;
  font-weight: 600;
  padding: 10px 18px;
  border-radius: var(--radius-sm);
  border: 1px solid transparent;
  cursor: pointer;
  text-decoration: none;
  transition: background-color 0.15s ease, border-color 0.15s ease;
}
.btn:hover { text-decoration: none; }
.btn-primary {
  background: var(--accent-primary);
  color: #FFFFFF;
  box-shadow: var(--shadow-xs);
}
.btn-primary:hover { background: var(--accent-primary-hover); color: #FFFFFF; }
.btn-secondary {
  background: var(--bg-primary);
  color: var(--text-primary);
  border-color: var(--border-strong);
}
.btn-secondary:hover { background: var(--bg-secondary); border-color: #94A3B8; }
.btn-sm { padding: 6px 12px; font-size: 13px; }

.badge {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 4px;
  border: 1px solid transparent;
  line-height: 1.3;
  letter-spacing: 0.01em;
}
.badge-ok { background: var(--status-ok-bg); color: #065F46; border-color: var(--status-ok-border); }
.badge-warn { background: var(--status-warn-bg); color: #854D0E; border-color: var(--status-warn-border); }
.badge-deny { background: var(--status-deny-bg); color: #991B1B; border-color: var(--status-deny-border); }
.badge-neutral { background: var(--bg-secondary); color: var(--text-secondary); border-color: var(--border); }
.badge-indigo { background: var(--accent-primary-soft); color: #4338CA; border-color: #DDD6FE; }
.badge-security { background: var(--accent-security-soft); color: #9A3412; border-color: #FCD9B6; }

/* ---------- Screen 1: Hero & Entry Paths ---------- */
.hero-band {
  background: var(--bg-primary);
  border-bottom: 1px solid var(--border);
}
.hero-inner {
  max-width: 1440px;
  margin: 0 auto;
  padding: 40px 24px 36px;
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1.15fr);
  gap: 40px;
  align-items: center;
}
.eyebrow {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-secondary);
  margin-bottom: 12px;
}
.eyebrow-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: var(--accent-security);
  flex-shrink: 0;
}
.hero-title {
  margin: 0 0 10px;
  font-size: 38px;
  line-height: 1.15;
  font-weight: 700;
  letter-spacing: -0.03em;
  color: var(--text-primary);
}
.hero-tagline {
  margin: 0 0 14px;
  font-size: 18px;
  line-height: 1.45;
  font-weight: 500;
  color: var(--text-primary);
}
.hero-desc {
  margin: 0 0 24px;
  font-size: 15px;
  color: var(--text-secondary);
  max-width: 540px;
}
.hero-actions { display: flex; flex-wrap: wrap; gap: 12px; }
.hero-visual {
  width: 100%;
  overflow: hidden;
  border-radius: var(--radius-md);
}
.hero-visual img, .hero-visual svg {
  display: block;
  width: 100%;
  height: auto;
}

/* Learning Paths + Evidence Strip */
.paths-band {
  background: var(--bg-secondary);
  border-bottom: 1px solid var(--border);
}
.paths-inner {
  max-width: 1440px;
  margin: 0 auto;
  padding: 20px 24px;
}
.paths-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.path-entry {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 16px 18px;
  color: var(--text-primary);
  text-decoration: none;
  transition: border-color 0.15s ease, box-shadow 0.15s ease;
}
.path-entry:hover {
  border-color: var(--accent-primary);
  box-shadow: var(--shadow-sm);
  text-decoration: none;
}
.path-kicker {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 600;
  color: var(--accent-primary);
  margin-bottom: 4px;
}
.path-entry h2 { margin: 0 0 6px; font-size: 15px; font-weight: 600; color: var(--text-primary); }
.path-entry p { margin: 0 0 10px; font-size: 13.5px; color: var(--text-secondary); line-height: 1.5; }
.path-cta { font-size: 13px; font-weight: 600; color: var(--accent-primary); }

.evidence-strip {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
}
.evidence-metrics { display: flex; flex-wrap: wrap; gap: 24px; align-items: center; }
.ev-stat { display: flex; align-items: baseline; gap: 7px; }
.ev-stat strong { font-family: var(--font-mono); font-size: 14px; font-weight: 700; color: var(--text-primary); }
.ev-stat span { font-size: 13px; color: var(--text-secondary); }
.ev-provenance {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--text-secondary);
}

/* ---------- Screen 1: Stripe 3-Column Documentation Workspace ---------- */
.docs-shell {
  max-width: 1440px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 260px minmax(0, 1fr) 248px;
  min-height: calc(100vh - 60px);
}
.docs-left {
  position: sticky;
  top: 60px;
  height: calc(100vh - 60px);
  overflow-y: auto;
  padding: 24px 16px 32px 24px;
  border-right: 1px solid var(--border);
  background: var(--bg-primary);
}
.sidebar-label {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-secondary);
  margin: 0 0 10px;
  padding: 0 8px;
}
.sidebar-progress {
  margin: 0 8px 16px;
}
.sidebar-progress-meta {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: var(--text-secondary);
  margin-bottom: 6px;
}
.sidebar-progress progress {
  width: 100%;
  height: 5px;
  border: none;
  border-radius: 999px;
  background: var(--bg-canvas);
  accent-color: var(--accent-primary);
}
.step-btn {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  text-align: left;
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-sm);
  padding: 8px 10px;
  margin-bottom: 3px;
  font-family: var(--font-sans);
  font-size: 13.5px;
  font-weight: 500;
  color: var(--text-secondary);
  cursor: pointer;
}
.step-btn:hover { background: var(--bg-secondary); color: var(--text-primary); }
.step-btn[aria-current="step"] {
  background: var(--accent-primary-soft);
  color: var(--accent-primary);
  font-weight: 600;
}
.step-dur {
  font-family: var(--font-mono);
  font-size: 11px;
  color: var(--text-secondary);
  flex-shrink: 0;
}
.step-btn[aria-current="step"] .step-dur { color: var(--accent-primary); }

.docs-center {
  min-width: 0;
  padding: 36px 48px 64px;
  max-width: 820px;
}
.docs-right {
  position: sticky;
  top: 60px;
  height: calc(100vh - 60px);
  overflow-y: auto;
  padding: 28px 24px 32px 20px;
  border-left: 1px solid var(--border);
  background: var(--bg-primary);
  font-size: 13px;
}
.rail-section { margin-bottom: 24px; }
.rail-title {
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-secondary);
  margin: 0 0 10px;
}
.toc-list { list-style: none; margin: 0; padding: 0; border-left: 1px solid var(--border); }
.toc-list li { margin: 0; }
.toc-list a {
  display: block;
  padding: 4px 0 4px 12px;
  color: var(--text-secondary);
  font-size: 12.5px;
  line-height: 1.45;
  text-decoration: none;
}
.toc-list a:hover { color: var(--accent-primary); border-left: 2px solid var(--accent-primary); margin-left: -1px; padding-left: 11px; }
.api-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.api-chip {
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: var(--text-primary);
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: 4px;
  padding: 2px 7px;
}
.source-list { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: 6px; }
.source-list a { font-family: var(--font-mono); font-size: 12px; color: var(--accent-primary); word-break: break-all; }
.rail-pager { display: flex; gap: 8px; margin-top: 8px; }
.rail-pager button {
  flex: 1;
  padding: 6px 10px;
  font-size: 12.5px;
  font-weight: 600;
  background: var(--bg-secondary);
  color: var(--text-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  cursor: pointer;
}
.rail-pager button:hover:not(:disabled) { border-color: var(--accent-primary); color: var(--accent-primary); }
.rail-pager button:disabled { opacity: 0.45; cursor: not-allowed; }

/* Editorial Typography & Stripe Code Blocks */
.step-pane { display: none; }
.step-pane.active { display: block; }
.module-kicker {
  font-family: var(--font-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--accent-primary);
  margin-bottom: 6px;
}
.docs-center h1, .prose h1 {
  margin: 0 0 12px;
  font-size: 28px;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--text-primary);
}
.docs-center h2, .prose h2 {
  margin: 32px 0 12px;
  font-size: 20px;
  line-height: 1.3;
  font-weight: 600;
  letter-spacing: -0.015em;
  color: var(--text-primary);
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border);
}
.docs-center h3, .prose h3 {
  margin: 24px 0 8px;
  font-size: 16px;
  line-height: 1.4;
  font-weight: 600;
  color: var(--text-primary);
}
.docs-center p, .prose p { margin: 0 0 14px; color: var(--text-primary); }
.docs-center ul, .docs-center ol, .prose ul, .prose ol { margin: 0 0 16px; padding-left: 22px; }
.docs-center li, .prose li { margin-bottom: 6px; }
.docs-center hr, .prose hr { border: 0; border-top: 1px solid var(--border); margin: 28px 0; }
.docs-center blockquote, .prose blockquote {
  margin: 18px 0;
  padding: 12px 16px;
  background: var(--bg-secondary);
  border-left: 3px solid var(--accent-security);
  border-radius: 0 var(--radius-sm) var(--radius-sm) 0;
  color: var(--text-primary);
}
.docs-center blockquote p:last-child, .prose blockquote p:last-child { margin-bottom: 0; }

code {
  font-family: var(--font-mono);
  font-size: 0.87em;
  background: var(--bg-canvas);
  color: var(--text-primary);
  padding: 2px 5px;
  border-radius: 4px;
}

.code-wrap {
  margin: 18px 0;
  border-radius: var(--radius-md);
  overflow: hidden;
  border: 1px solid #1E293B;
  background: var(--code-bg);
  box-shadow: var(--shadow-xs);
}
.code-wrap.is-terminal {
  border-left: 3px solid var(--status-ok);
}
.code-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 14px;
  background: var(--code-head);
  border-bottom: 1px solid #293548;
  font-family: var(--font-mono);
  font-size: 11.5px;
  color: #98A2B3;
}
.code-head .lang-group { display: inline-flex; align-items: center; gap: 8px; }
.code-head .lang-tag { text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; color: #CBD5E1; }
.code-head .term-pill {
  font-size: 10px;
  padding: 1px 6px;
  border-radius: 3px;
  background: rgba(22, 132, 91, 0.22);
  color: #6EE7B7;
}
.copy-btn {
  background: transparent;
  color: #CBD5E1;
  border: 1px solid #475467;
  border-radius: 4px;
  padding: 3px 9px;
  font-family: var(--font-sans);
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.copy-btn:hover { background: #344054; color: #FFFFFF; }
.code-wrap pre {
  margin: 0;
  padding: 14px 16px;
  overflow-x: auto;
  font-family: var(--font-mono);
  font-size: 12.8px;
  line-height: 1.6;
  color: var(--code-ink);
}
.code-wrap pre code { background: transparent; color: inherit; padding: 0; font-size: inherit; }
.tok-kw { color: #C4B5FD; font-weight: 600; }
.tok-str { color: #86EFAC; }
.tok-com { color: #94A3B8; font-style: italic; }
.tok-num { color: #FDBA74; }

.table-wrap {
  width: 100%;
  overflow-x: auto;
  margin: 18px 0;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
}
table { width: 100%; border-collapse: collapse; font-size: 13.5px; background: var(--bg-primary); }
td code { word-break: break-word; overflow-wrap: anywhere; }
th, td {
  padding: 10px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
tbody tr:last-child td { border-bottom: none; }
th {
  background: var(--bg-secondary);
  font-weight: 600;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: var(--text-secondary);
}

figure.diagram {
  margin: 22px 0;
  padding: 16px;
  background: var(--bg-canvas);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
}
figure.diagram img { display: block; max-width: 100%; height: auto; margin: 0 auto; border-radius: 4px; background: #FFFFFF; }
figure.diagram figcaption { margin-top: 10px; font-size: 12.5px; color: var(--text-secondary); text-align: center; }

.pager-bar {
  margin-top: 40px;
  padding-top: 20px;
  border-top: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  gap: 12px;
}
.pager-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border-strong);
  background: var(--bg-primary);
  color: var(--text-primary);
  font-family: var(--font-sans);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
}
.pager-btn:hover:not(:disabled) { border-color: var(--accent-primary); color: var(--accent-primary); }
.pager-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.pager-btn.next { background: var(--accent-primary); border-color: var(--accent-primary); color: #FFFFFF; }
.pager-btn.next:hover:not(:disabled) { background: var(--accent-primary-hover); color: #FFFFFF; }

/* ---------- Screen 2: Interactive Security Decision Lab ---------- */
.page-container {
  max-width: 1440px;
  margin: 0 auto;
  padding: 28px 24px 56px;
}
.lab-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 16px;
  padding-bottom: 20px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 24px;
}
.lab-header h1 { margin: 0 0 6px; font-size: 28px; font-weight: 700; letter-spacing: -0.025em; }
.lab-header p { margin: 0; color: var(--text-secondary); max-width: 720px; font-size: 14.5px; }
.provenance-legend { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }

.lab-grid {
  display: grid;
  grid-template-columns: 310px minmax(0, 1fr) 380px;
  gap: 20px;
  align-items: start;
}
.lab-panel {
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  box-shadow: var(--shadow-xs);
}
.lab-panel-title {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--text-secondary);
  padding-bottom: 12px;
  margin: 0 0 14px;
  border-bottom: 1px solid var(--border);
}
.ctrl-stack { display: flex; flex-direction: column; gap: 12px; }
.ctrl label {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 4px;
}
.ctrl select {
  width: 100%;
  padding: 8px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  font-family: var(--font-sans);
  font-size: 13px;
  color: var(--text-primary);
  background: var(--bg-primary);
}
.predict-box {
  margin-top: 16px;
  padding: 12px;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
}
.predict-toggle-label {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
}
.predict-controls {
  display: none;
  flex-direction: column;
  gap: 8px;
  margin-top: 10px;
}
.predict-controls select {
  width: 100%;
  padding: 7px 10px;
  border: 1px solid var(--border-strong);
  border-radius: var(--radius-sm);
  font-size: 12.5px;
  background: var(--bg-primary);
}
.predict-feedback { font-size: 12.5px; font-weight: 600; margin-top: 8px; display: block; }

/* Center 7-Stage Vertical Boundary Flow */
.flow-canvas {
  background: var(--bg-canvas);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
}
.flow-list { display: flex; flex-direction: column; gap: 0; }
.flow-step {
  display: grid;
  grid-template-columns: 28px minmax(0, 1fr) auto;
  gap: 12px;
  align-items: center;
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  padding: 11px 14px;
}
.flow-step.is-boundary-1 { border-left: 3px solid var(--accent-security); }
.flow-step.is-boundary-2 { border-left: 3px solid var(--accent-primary); }
.flow-step.state-allowed { border-color: var(--status-ok-border); }
.flow-step.state-denied { border-color: var(--status-deny-border); background: #FFFBFB; }
.flow-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-mono);
  font-size: 11px;
  font-weight: 700;
  color: var(--text-secondary);
}
.flow-step.state-allowed .flow-num { background: var(--status-ok-bg); border-color: var(--status-ok-border); color: var(--status-ok); }
.flow-step.state-denied .flow-num { background: var(--status-deny-bg); border-color: var(--status-deny-border); color: var(--status-deny); }
.flow-body strong { display: block; font-size: 13.5px; color: var(--text-primary); line-height: 1.3; }
.flow-body span { display: block; font-size: 12px; color: var(--text-secondary); font-family: var(--font-mono); margin-top: 2px; }
.flow-connector {
  width: 2px;
  height: 12px;
  background: var(--border-strong);
  margin-left: 25px;
}

/* Right Evidence Inspector */
.inspector-head {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 14px;
}
.inspector-outcome {
  font-family: var(--font-mono);
  font-size: 16px;
  font-weight: 700;
  color: var(--text-primary);
}
.kv-list { display: flex; flex-direction: column; gap: 10px; }
.kv-item { padding-bottom: 10px; border-bottom: 1px solid var(--border); }
.kv-item:last-child { border-bottom: none; padding-bottom: 0; }
.kv-label {
  font-family: var(--font-mono);
  font-size: 10.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--text-secondary);
  margin-bottom: 3px;
}
.kv-val { font-size: 13px; color: var(--text-primary); word-break: break-word; }
.kv-val code { display: block; padding: 6px 8px; font-size: 11.5px; overflow-x: auto; white-space: pre-wrap; }

/* Bottom Challenges Section */
.challenges-section {
  margin-top: 28px;
  padding-top: 24px;
  border-top: 1px solid var(--border);
}
.challenges-section h2 { margin: 0 0 6px; font-size: 18px; font-weight: 700; }
.challenges-section > p { margin: 0 0 16px; color: var(--text-secondary); font-size: 14px; }
.challenges-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.challenge-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 12px;
}
.challenge-card h3 { margin: 0 0 6px; font-size: 14.5px; font-weight: 600; color: var(--text-primary); }
.challenge-card p { margin: 0; font-size: 13px; color: var(--text-secondary); line-height: 1.5; }
.challenge-footer { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.challenge-footer a { font-size: 12.5px; font-weight: 600; }

/* ---------- Screen 3: Judge Walkthrough & Evidence Registry ---------- */
.review-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 0.7fr);
  gap: 28px;
  align-items: start;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border);
  margin-bottom: 28px;
}
.review-hero h1 { margin: 0 0 10px; font-size: 32px; font-weight: 700; letter-spacing: -0.025em; line-height: 1.2; }
.review-hero p { margin: 0 0 12px; color: var(--text-secondary); font-size: 15px; }
.review-actions-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.review-links { display: flex; flex-wrap: wrap; gap: 12px; font-size: 13px; font-weight: 600; padding-top: 4px; }

.matrix-6 {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 32px;
}
.metric-tile {
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 14px 16px;
}
.metric-tile strong {
  display: block;
  font-family: var(--font-mono);
  font-size: 22px;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
  margin-bottom: 4px;
}
.metric-tile span { font-size: 12.5px; color: var(--text-secondary); display: block; line-height: 1.35; }

.stages-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
  margin: 18px 0 28px;
}
.stage-card {
  background: var(--bg-primary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 18px;
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.stage-card.stage-a { border-top: 3px solid var(--status-deny); }
.stage-card.stage-b { border-top: 3px solid var(--accent-security); }
.stage-card.stage-c { border-top: 3px solid var(--status-ok); }
.stage-card h3 { margin: 0; font-size: 16px; font-weight: 700; }
.stage-card p { margin: 0; font-size: 13.5px; color: var(--text-secondary); }
.stage-snippet {
  margin: 4px 0;
  padding: 10px 12px;
  background: var(--code-bg);
  color: var(--code-ink);
  border-radius: var(--radius-sm);
  font-family: var(--font-mono);
  font-size: 11.5px;
  line-height: 1.5;
  overflow-x: auto;
}

.adapt-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
  margin: 16px 0 28px;
}
.adapt-card {
  background: var(--bg-secondary);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  padding: 16px;
}
.adapt-card h3 { margin: 8px 0 6px; font-size: 14.5px; font-weight: 700; }
.adapt-card p { margin: 0; font-size: 13px; color: var(--text-secondary); line-height: 1.5; }

.limitations-box {
  margin-top: 32px;
  padding: 20px 22px;
  background: var(--status-warn-bg);
  border: 1px solid var(--status-warn-border);
  border-left: 4px solid var(--status-warn);
  border-radius: var(--radius-md);
}
.limitations-box h2 { margin: 0 0 10px; font-size: 16px; font-weight: 700; color: #713F12; border: none; padding: 0; }
.limitations-box ul { margin: 0; padding-left: 20px; color: #713F12; font-size: 13.5px; }
.limitations-box li { margin-bottom: 6px; }

/* ---------- Responsive Breakpoints ---------- */
@media (max-width: 1180px) {
  .docs-shell { grid-template-columns: 240px minmax(0, 1fr); }
  .docs-right { display: none; }
  .docs-center { padding: 32px 32px 56px; }
  .lab-grid { grid-template-columns: 280px minmax(0, 1fr); }
  .lab-grid > .lab-panel:last-child { grid-column: 1 / -1; }
  .matrix-6 { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .adapt-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}

@media (max-width: 900px) {
  .hero-inner { grid-template-columns: 1fr; padding: 28px 16px; gap: 24px; }
  .hero-title { font-size: 30px; }
  .paths-grid, .stages-grid, .challenges-grid, .review-hero { grid-template-columns: 1fr; }
  .docs-shell { grid-template-columns: 1fr; }
  .mobile-menu-btn { display: inline-flex; }
  .docs-left {
    display: none;
    position: fixed;
    top: 60px;
    left: 0;
    right: 0;
    bottom: 0;
    height: auto;
    z-index: 95;
    border-right: none;
    background: var(--bg-primary);
    padding: 20px 16px 32px;
    overflow-y: auto;
    box-shadow: var(--shadow-sm);
  }
  .docs-left.open { display: block; }
  .docs-center { padding: 24px 16px 48px; }
  .lab-grid { grid-template-columns: 1fr; }
  .matrix-6 { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .adapt-grid { grid-template-columns: 1fr; }
}

@media (max-width: 680px) {
  .header-inner {
    height: auto;
    min-height: 56px;
    padding: 10px 14px;
    flex-wrap: wrap;
    gap: 8px;
  }
  .header-left { width: 100%; justify-content: space-between; }
  .version-pill { display: none; }
  .primary-nav {
    width: 100%;
    justify-content: space-between;
    border-top: 1px solid var(--border);
    padding-top: 8px;
    gap: 4px;
  }
  .primary-nav a { padding: 6px 8px; font-size: 12.5px; }
  .docs-left { top: 96px; }
  .page-container { padding: 20px 14px 40px; }
  .paths-inner { padding: 16px 14px; }
  .hero-title { font-size: 26px; }
  .hero-tagline { font-size: 16px; }
  .pager-bar { flex-direction: column; }
  .pager-btn { justify-content: center; }
}
"""
