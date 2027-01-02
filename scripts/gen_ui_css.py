#!/usr/bin/env python3
"""Generate ui/static/app.css from the utility classes used in ui/index.html.

Replaces the Tailwind play CDN (407 KB runtime JIT) with a small static
stylesheet. BASE_CSS below is the single source of truth for component and
theme styles; the inline <style> block in index.html was removed on purpose.

Rerun after changing class names in index.html:

    python scripts\\gen_ui_css.py          # regenerate app.css
    python scripts\\gen_ui_css.py --check  # report unmapped tokens, exit 1 if any

The file is the artifact: edit the maps below, rerun, never hand-edit app.css.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HTML = ROOT / "ui" / "index.html"
OUT = ROOT / "ui" / "static" / "app.css"

REM = {
    "0.5": "0.15rem", "1": "0.3125rem", "1.5": "0.4375rem", "2": "0.625rem",
    "2.5": "0.75rem", "3": "0.875rem", "4": "1.125rem", "5": "1.375rem",
    "6": "1.75rem", "7": "2.125rem", "8": "2.375rem", "10": "3rem", "12": "3.5rem", "14": "4rem", "16": "4.5rem", "20": "5.5rem",
    "24": "6.5rem", "28": "7rem", "32": "8.5rem", "40": "11rem", "48": "13rem", "52": "14rem", "56": "15rem", "64": "17rem", "72": "19rem",
}

UTILS = {
    # layout / position
    "absolute": "position:absolute",
    "relative": "position:relative",
    "fixed": "position:fixed",
    "inset-0": "top:0;right:0;bottom:0;left:0",
    "top-0": "top:0", "bottom-0": "bottom:0",
    "top-4": "top:1.25rem", "right-4": "right:1.25rem",
    "top-16": "top:4.5rem", "top-24": "top:5.5rem",
    "w-px": "width:1px",
    "z-50": "z-index:50",
    "z-40": "z-index:40",
    "bottom-4": "bottom:1.25rem",
    "overflow-auto": "overflow:auto",
    "max-h-40": "max-height:11rem",
    "flex": "display:flex", "grid": "display:grid", "hidden": "display:none", "block": "display:block",
    "flex-col": "flex-direction:column",
    "flex-1": "flex:1 1 0%",
    "shrink-0": "flex-shrink:0",
    "items-center": "align-items:center",
    "items-start": "align-items:flex-start",
    "justify-between": "justify-content:space-between",
    "justify-center": "justify-content:center",
    "grid-cols-1": "grid-template-columns:repeat(1,minmax(0,1fr))",
    "grid-cols-2": "grid-template-columns:repeat(2,minmax(0,1fr))",
    "grid-cols-3": "grid-template-columns:repeat(3,minmax(0,1fr))",
    "grid-cols-4": "grid-template-columns:repeat(4,minmax(0,1fr))",
    "sm:grid-cols-4": ("@media(min-width:640px)", "grid-template-columns:repeat(4,minmax(0,1fr))"),
    "md:grid-cols-2": ("@media(min-width:768px)", "grid-template-columns:repeat(2,minmax(0,1fr))"),
    "md:grid-cols-3": ("@media(min-width:768px)", "grid-template-columns:repeat(3,minmax(0,1fr))"),
    "md:grid-cols-4": ("@media(min-width:768px)", "grid-template-columns:repeat(4,minmax(0,1fr))"),
    "col-span-2": "grid-column:span 2",
    "md:col-span-2": ("@media(min-width:768px)", "grid-column:span 2"),
    "md:grid-cols-[1fr_300px]": ("@media(min-width:768px)", "grid-template-columns:1fr 330px"),
    "lg:grid-cols-2": ("@media(min-width:1024px)", "grid-template-columns:repeat(2,minmax(0,1fr))"),
    "lg:grid-cols-3": ("@media(min-width:1024px)", "grid-template-columns:repeat(3,minmax(0,1fr))"),
    "lg:grid-cols-4": ("@media(min-width:1024px)", "grid-template-columns:repeat(4,minmax(0,1fr))"),
    "sm:grid-cols-2": ("@media(min-width:640px)", "grid-template-columns:repeat(2,minmax(0,1fr))"),
    "lg:col-span-2": ("@media(min-width:1024px)", "grid-column:span 2"),
    "xl:grid-cols-[1fr_320px]": ("@media(min-width:1280px)", "grid-template-columns:1fr 360px"),
    "flex-wrap": "flex-wrap:wrap",
    "whitespace-nowrap": "white-space:nowrap",
    "justify-end": "justify-content:flex-end",
    "min-w-0": "min-width:0",
    "min-h-0": "min-height:0",
    "ml-auto": "margin-left:auto",
    "overflow-hidden": "overflow:hidden",
    "overflow-x-auto": "overflow-x:auto",
    "overflow-y-auto": "overflow-y:auto",
    "cursor-pointer": "cursor:pointer",
    "object-cover": "object-fit:cover",
    "object-contain": "object-fit:contain",
    "resize-none": "resize:none",
    "transition-all": "transition:all .15s ease",
    "rounded-full": "border-radius:9999px",
    "rounded-lg": "border-radius:.625rem",
    "border-2": "border-width:2px",
    "border-dashed": "border-style:dashed",
    "max-w-[160px]": "max-width:180px",
    "hover:border-[var(--accent)]": ("hover", "border-color:var(--accent)"),
    # typography
    "text-center": "text-align:center",
    "text-left": "text-align:left",
    "text-sm": "font-size:.9375rem",
    "text-xs": "font-size:.8125rem",
    "text-xl": "font-size:1.25rem",
    "font-bold": "font-weight:700",
    "leading-tight": "line-height:1.25",
    "font-medium": "font-weight:500",
    "font-semibold": "font-weight:600",
    "truncate": "overflow:hidden;text-overflow:ellipsis;white-space:nowrap",
}
for n, r in REM.items():
    UTILS[f"gap-{n}"] = f"gap:{r}"
    UTILS[f"gap-x-{n}"] = f"column-gap:{r}"
    UTILS[f"gap-y-{n}"] = f"row-gap:{r}"
    UTILS[f"mb-{n}"] = f"margin-bottom:{r}"
    UTILS[f"mt-{n}"] = f"margin-top:{r}"
    UTILS[f"ml-{n}"] = f"margin-left:{r}"
    UTILS[f"p-{n}"] = f"padding:{r}"
    UTILS[f"px-{n}"] = f"padding-left:{r};padding-right:{r}"
    UTILS[f"py-{n}"] = f"padding-top:{r};padding-bottom:{r}"
    UTILS[f"pr-{n}"] = f"padding-right:{r}"
    UTILS[f"pt-{n}"] = f"padding-top:{r}"
    UTILS[f"pb-{n}"] = f"padding-bottom:{r}"
    UTILS[f"pl-{n}"] = f"padding-left:{r}"
    UTILS[f"h-{n}"] = f"height:{r}"
    UTILS[f"w-{n}"] = f"width:{r}"
    UTILS[f"max-h-{n}"] = f"max-height:{r}"
    UTILS[f"space-y-{n}"] = ("space", f">*+*{{margin-top:{r}}}")
UTILS["h-screen"] = "height:100vh"
UTILS["h-full"] = "height:100%"
UTILS["w-full"] = "width:100%"
UTILS["mb-0"] = "margin-bottom:0"
UTILS["pointer-events-none"] = "pointer-events:none"
UTILS["rounded-sm"] = "border-radius:.25rem"

# component classes defined in BASE_CSS, not generated as utilities
BASE = {
    "btn", "btn-primary", "btn-soft", "btn-ghost",
    "chip", "c-queued", "c-running", "c-completed", "c-failed", "c-cancelled",
    "field", "nav-item", "side-status", "label", "muted", "panel", "toast", "alert-err",
    "empty-state", "empty-thumb", "ic", "compare-range", "f", "tbl", "group",
    # agent operations screen
    "agent-task", "agent-task-on", "agent-row", "agent-meta", "agent-ev", "agent-ev-head",
    "agent-sliders", "agent-num", "agent-act", "agent-check",
    # shell (mockup 2026-12-27): topbar, rail, status bar, mobile bottom nav
    "topbar", "topbar-left", "topbar-right", "topbar-brand", "topbar-sep",
    "topbar-screen", "topbar-btn", "tb-on", "tb-dim", "brand-mark", "shell",
    "rail", "rail-item", "rail-active", "rail-toggle", "rail-label", "maincol",
    "hamburger", "statusbar", "status-item", "status-dot", "status-addr",
    "bottomnav", "bottomnav-item", "bottomnav-active",
}

BASE_CSS = """/* ===== reset (preflight-lite) ===== */
*,*::before,*::after{box-sizing:border-box;border-width:0;border-style:solid;border-color:var(--border)}
html{-webkit-text-size-adjust:100%;line-height:1.5}
body{margin:0}
h1,h2,h3{font-size:inherit;font-weight:inherit;margin:0}
p{margin:0}
button,input,select,textarea{font:inherit;color:inherit;margin:0}
button{background:transparent;padding:0;cursor:pointer}
:disabled{cursor:not-allowed}
img,video{display:block;max-width:100%}
table{border-collapse:collapse}
a{color:inherit;text-decoration:none}

/* ===== theme (Studio Neutral: adaptive dark default + light override) ===== */
:root{
  color-scheme:dark;
  --bg:#0A0B0C; --panel:#121416; --panel-2:#1B1E21; --border:#272B2F;
  --text:#F2F4F3; --muted:#959C9F; --accent:#D1FE17; --accent-2:#E0FF5C; --on-accent:#0C0E08;
  --ok:#3ECF8E; --warn:#E8B339; --err:#F47C7C;
  --err-bg:rgba(248,113,113,.12); --err-bg-soft:rgba(248,113,113,.08); --err-border:rgba(248,113,113,.25);
  --ring:rgba(209,254,23,.3);
  /* ---- design tokens: radius ---- */
  --radius-sm:8px; --radius-md:10px; --radius-lg:14px; --radius-pill:9999px;
  /* ---- design tokens: spacing scale ---- */
  --sp-2:0.625rem; --sp-3:0.875rem;
  /* ---- design tokens: control sizing ---- */
  --ctl-h:2.25rem;        /* 36px standard button / input / select */
  --ctl-h-sm:2rem;        /* 32px compact control */
  /* ---- design tokens: type scale ---- */
  --fs-label:0.75rem; --fs-chip:0.75rem; --fs-xs:0.8125rem;
  --fs-sm:0.9375rem;
  /* ---- design tokens: elevation ---- */
  --shadow-panel:inset 0 1px 0 rgba(255,255,255,.03),0 4px 12px -8px rgba(0,0,0,.45);
  --shadow-pop:0 8px 28px -12px rgba(0,0,0,.55);
}
html.light{ color-scheme:light; --bg:#F7F8FA; --panel:#FFFFFF; --panel-2:#F0F2F5; --border:#E2E6EC;
  --text:#16191F; --muted:#5B6472; --accent:#4D6600; --accent-2:#5F7D00; --on-accent:#FFFFFF;
  --ok:#1F9D6B; --warn:#C08A00; --err:#D9534F;
  --err-bg:rgba(217,83,79,.10); --err-bg-soft:rgba(217,83,79,.07); --err-border:rgba(217,83,79,.28);
  --ring:rgba(77,102,0,.25);
  --shadow-panel:inset 0 1px 0 rgba(255,255,255,.6),0 4px 10px -8px rgba(20,24,31,.2);
  --shadow-pop:0 10px 30px -14px rgba(20,24,31,.28); }
body{background:var(--bg);color:var(--text);
  font-family:"Segoe UI Variable","Segoe UI",ui-sans-serif,system-ui,sans-serif;
  -webkit-font-smoothing:antialiased;letter-spacing:-0.006em;}
h1,h2,h3{letter-spacing:-0.02em;}

/* ===== components ===== */
.panel{background:var(--panel);border:1px solid var(--border);border-radius:var(--radius-lg);box-shadow:var(--shadow-panel);}
/* promote the scroll area to its own compositor layer for smooth scrolling */
main{transform:translateZ(0);will-change:transform;}
.ic{width:18px;height:18px;stroke:currentColor;fill:none;stroke-width:1.6;stroke-linecap:round;stroke-linejoin:round;flex:none;}

/* --- buttons: one height scale, hierarchy via color not size --- */
.btn{display:inline-flex;align-items:center;justify-content:center;gap:.4rem;
  min-height:var(--ctl-h);padding:0 var(--sp-3);border-radius:var(--radius-md);
  font-size:var(--fs-sm);font-weight:500;line-height:1;white-space:nowrap;
  border:1px solid transparent;transition:background .15s,border-color .15s,color .15s,box-shadow .15s,transform .05s;}
.btn:active:not(:disabled){transform:translateY(1px);}
.btn:focus-visible{outline:2px solid var(--accent-2);outline-offset:2px;}
.btn:disabled{opacity:.45;cursor:not-allowed;}
.btn-primary{background:var(--accent);color:var(--on-accent);font-weight:700;} .btn-primary:hover:not(:disabled){background:var(--accent-2);}
.btn-primary:focus-visible{outline:2px solid var(--accent-2);outline-offset:2px;}
.btn-soft{background:var(--panel-2);color:var(--text);border-color:var(--border);} .btn-soft:hover:not(:disabled){border-color:var(--accent);}
.btn-ghost{background:transparent;color:var(--muted);} .btn-ghost:hover:not(:disabled){color:var(--text);background:var(--panel-2);}

/* --- fields: consistent height + padding across input/select/textarea --- */
.field{background:var(--panel-2);border:1px solid var(--border);border-radius:var(--radius-md);
  color:var(--text);width:100%;font-size:var(--fs-sm);transition:border-color .15s,box-shadow .15s;}
.field:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px var(--ring);}
.field::placeholder{color:var(--muted);opacity:.85;}
input.field,select.field{height:var(--ctl-h);padding:0 var(--sp-3);}
textarea.field{padding:var(--sp-2) var(--sp-3);line-height:1.45;}
select.field{appearance:none;background-color:var(--panel-2);color:var(--text);background-image:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%23959C9F' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");background-repeat:no-repeat;background-position:right .6rem center;padding-right:2rem;text-overflow:ellipsis;}
select.field option,select.field optgroup{background-color:var(--panel-2);color:var(--text);}
html.light select.field{background-image:url("data:image/svg+xml;charset=utf-8,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%235B6472' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M6 9l6 6 6-6'/%3E%3C/svg%3E");}
input[type="checkbox"]{accent-color:var(--accent);width:17px;height:17px;flex:none;}
input[type="number"]{font-variant-numeric:tabular-nums;}

/* --- navigation --- */
.nav-item{display:flex;align-items:center;gap:.55rem;width:100%;min-height:var(--ctl-h-sm);
  padding:0 var(--sp-2);border-radius:var(--radius-md);color:var(--muted);
  font-size:var(--fs-sm);font-weight:500;border:1px solid transparent;transition:color .15s,background .15s,border-color .15s;}
.nav-item:hover{color:var(--text);background:var(--panel-2);}
.nav-item[aria-current="page"]{color:var(--text);background:var(--panel-2);border-color:var(--border);}
.nav-item:focus-visible{outline:2px solid var(--accent-2);outline-offset:1px;}
/* Non-interactive status line in the sidebar footer (no hover affordance). */
.side-status{display:flex;align-items:center;gap:.55rem;width:100%;min-height:1.375rem;
  padding:0 var(--sp-2);border-radius:var(--radius-md);color:var(--muted);
  font-size:var(--fs-xs);margin-top:.375rem;}

/* --- chips & labels --- */
.chip{display:inline-flex;align-items:center;gap:.3rem;border-radius:var(--radius-pill);
  font-size:var(--fs-chip);font-weight:600;padding:.14rem .5rem;line-height:1.3;white-space:nowrap;}
.c-queued{background:rgba(251,191,36,.12);color:var(--warn);} .c-running{background:var(--ring);color:var(--accent-2);}
.c-completed{background:rgba(52,211,153,.12);color:var(--ok);} .c-failed,.c-cancelled{background:rgba(248,113,113,.12);color:var(--err);}
.muted{color:var(--muted);}
.label{font-size:var(--fs-label);letter-spacing:.03em;color:var(--muted);text-transform:uppercase;font-weight:600;}
.f{display:flex;flex-direction:column;gap:.3rem;}

/* --- tables --- */
.tbl{width:100%;text-align:left;font-size:var(--fs-sm);}
.tbl thead th{padding:.3rem var(--sp-2) .3rem 0;color:var(--muted);font-size:var(--fs-label);font-weight:600;letter-spacing:.04em;text-transform:uppercase;border-bottom:1px solid var(--border);}
.tbl tbody td{padding:.4rem var(--sp-2) .4rem 0;border-top:1px solid var(--border);}
.tbl tbody tr:hover{background:var(--panel-2);}

/* --- feedback --- */
[x-cloak]{display:none!important;}
.toast{background:var(--panel);border:1px solid var(--border);border-radius:var(--radius-lg);box-shadow:var(--shadow-pop);}
.alert-err{background:var(--err-bg-soft);border:1px solid var(--err-border);border-radius:var(--radius-md);}
.empty-state{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.4rem;
  border:1px dashed var(--border);border-radius:var(--radius-md);color:var(--muted);
  font-size:var(--fs-xs);text-align:center;padding:var(--sp-3);background:var(--panel-2);}
.empty-thumb{background:var(--panel-2);color:var(--muted);font-size:var(--fs-chip);}
.compare-range{accent-color:var(--accent);}
kbd{font-family:inherit;}
@media (prefers-reduced-motion: reduce){*{transition:none!important;animation:none!important;}}
::-webkit-scrollbar{width:8px;height:8px}::-webkit-scrollbar-thumb{background:var(--border);border-radius:4px}

/* ===== shell (ARSITEKTUR-DAN-OPERASI.md 8.3): topbar / icon rail / status bar / bottom nav ===== */
.topbar{position:fixed;top:0;left:0;right:0;height:3.5rem;z-index:40;display:flex;align-items:center;
  justify-content:space-between;gap:.5rem;padding:0 var(--sp-3);
  background:var(--panel);border-bottom:1px solid var(--border);}
.topbar-left,.topbar-right{display:flex;align-items:center;gap:.5rem;min-width:0;}
.brand-mark{width:1.4rem;height:1.4rem;border-radius:.3rem;background:var(--accent);flex:none;}
.topbar-brand{display:flex;align-items:center;height:1.4rem;line-height:1.4rem;
  font-size:var(--fs-sm);font-weight:600;white-space:nowrap;}
.topbar-sep{color:var(--muted);font-size:var(--fs-sm);}
.topbar-screen{font-size:var(--fs-sm);color:var(--muted);overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.topbar-btn{display:inline-flex;align-items:center;gap:.35rem;min-height:var(--ctl-h-sm);padding:0 .6rem;
  border:1px solid var(--border);border-radius:var(--radius-sm);background:var(--panel-2);
  color:var(--muted);font-size:var(--fs-xs);font-weight:600;white-space:nowrap;
  transition:border-color .15s,color .15s;}
.topbar-btn:hover{color:var(--text);border-color:var(--accent);}
.topbar-btn:focus-visible{outline:2px solid var(--accent-2);outline-offset:1px;}
.tb-on{color:var(--text);}
.tb-dim{opacity:.55;}

.shell{height:100vh;padding-top:3.5rem;display:flex;min-width:0;}
.maincol{padding-bottom:2.25rem;}

/* --- sidebar: rail menu, item = ikon kiri + label kanan; mode ikon-saja via .rail-icons --- */
.rail{width:9rem;flex:none;display:flex;flex-direction:column;gap:.2rem;
  padding:.5rem .375rem 2.75rem;background:var(--panel);border-right:1px solid var(--border);overflow-y:auto;}
.rail-item{display:flex;flex-direction:row;align-items:center;justify-content:flex-start;gap:.5rem;
  padding:.375rem .5rem;min-height:2.25rem;border-radius:var(--radius-sm);color:var(--muted);
  transition:color .15s,background .15s;}
.rail-item .ic{width:1.25rem;height:1.25rem;display:block;}
.bottomnav-item .ic{display:block;}
.rail-label{font-size:var(--fs-xs);line-height:1.2;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;}
.rail-item:hover{color:var(--text);background:var(--panel-2);}
.rail-item:focus-visible{outline:2px solid var(--accent-2);outline-offset:1px;}
.rail-active{background:var(--accent);color:var(--on-accent);}
.rail-active:hover{background:var(--accent);color:var(--on-accent);}
.rail-toggle{margin-bottom:.15rem;justify-content:flex-end;}
/* Panah toggle berputar 180° di mode ikon-saja (arah expand vs collapse). */
.rail-toggle .ic{transition:transform .15s;}
.rail.rail-icons .rail-toggle .ic{transform:rotate(180deg);}
/* Mode ikon-saja sidebar: label disembunyikan, rail dipersempit, ikon di tengah.
   Ditoggle lewat tombol .rail-toggle di atas rail (ikut tersembunyi di <=767px,
   di mana bottomnav yang dipakai). */
.rail.rail-icons{width:3.25rem;padding:.5rem .25rem 2.75rem;}
.rail.rail-icons .rail-label{display:none;}
.rail.rail-icons .rail-item{justify-content:center;padding:.375rem 0;}

/* --- bottom status bar (desktop) --- */
.statusbar{position:fixed;bottom:0;left:0;right:0;height:2.25rem;z-index:40;display:flex;align-items:center;
  gap:1rem;padding:0 var(--sp-3);background:var(--panel);border-top:1px solid var(--border);
  font-size:var(--fs-xs);color:var(--muted);}
.status-item{display:inline-flex;align-items:center;gap:.4rem;white-space:nowrap;}
.status-dot{width:.5rem;height:.5rem;border-radius:9999px;flex:none;}
.status-addr{margin-left:auto;white-space:nowrap;}

/* --- mobile bottom nav (≤767px): rail & status bar hidden, nav replaces them --- */
.bottomnav{position:fixed;bottom:0;left:0;right:0;height:3.75rem;z-index:40;display:none;align-items:stretch;
  background:var(--panel);border-top:1px solid var(--border);}
.bottomnav-item{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.25rem;
  font-size:.6875rem;font-weight:500;color:var(--muted);}
.bottomnav-item .ic{width:1.4rem;height:1.4rem;}
.bottomnav-item:focus-visible{outline:2px solid var(--accent-2);outline-offset:-2px;}
.bottomnav-active{color:var(--accent);font-weight:600;}
@media(max-width:767px){
  .rail{display:none}
  .statusbar{display:none}
  .bottomnav{display:flex}
  .maincol{padding-bottom:3.75rem}
  .hamburger{display:none}
  .topbar-sep,.topbar-screen{display:none}
}

/* --- AI orchestrator panel (home) --- */
.orch-panel{border-left:3px solid var(--accent);}
.orch-badge{display:inline-flex;align-items:center;padding:.15rem .5rem;border-radius:9999px;
  background:var(--panel-2);border:1px solid var(--border);font-size:var(--fs-xs);font-weight:600;color:var(--muted);}
.orch-badge-warn{color:var(--warn);border-color:var(--warn);}
.orch-steps{list-style:none;margin:.5rem 0 0;padding:0;display:flex;flex-direction:column;gap:.35rem;font-size:var(--fs-xs);}
.orch-steps li{display:flex;align-items:flex-start;gap:.5rem;}
.orch-stepnum{flex:none;display:inline-flex;align-items:center;justify-content:center;width:1.1rem;height:1.1rem;
  border-radius:9999px;background:var(--accent);color:var(--on-accent);font-size:.625rem;font-weight:700;}

/* --- agent operations screen (task board, approval center, inspector) --- */
.agent-task{border:1px solid var(--border);border-radius:var(--radius-md);background:var(--panel-2);
  padding:var(--sp-2) var(--sp-3);display:flex;flex-direction:column;gap:.3rem;cursor:pointer;text-align:left;width:100%;}
.agent-task:hover{border-color:var(--accent);}
.agent-task:focus-visible{outline:2px solid var(--accent-2);outline-offset:1px;}
.agent-task-on{border-color:var(--accent);box-shadow:0 0 0 2px var(--ring);}
.agent-row{border:1px solid var(--border);border-radius:var(--radius-md);background:var(--panel-2);
  padding:var(--sp-2) var(--sp-3);display:flex;flex-direction:column;gap:.35rem;min-width:0;}
.agent-meta{font-size:var(--fs-xs);color:var(--muted);overflow-wrap:anywhere;}
.agent-ev{border-left:2px solid var(--border);padding-left:.55rem;font-size:var(--fs-xs);display:flex;flex-direction:column;gap:.15rem;}
.agent-ev-head{display:flex;align-items:center;justify-content:space-between;gap:.5rem;flex-wrap:wrap;}
.agent-sliders{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:.5rem;}
@media(min-width:768px){.agent-sliders{grid-template-columns:repeat(4,minmax(0,1fr));}}
.agent-num{display:flex;flex-direction:column;gap:.2rem;font-size:var(--fs-xs);color:var(--muted);min-width:0;}
.agent-act{min-height:1.75rem;padding:0 .55rem;font-size:var(--fs-xs);}
.agent-check{display:flex;align-items:center;gap:.35rem;font-size:var(--fs-xs);color:var(--text);}
.agent-board-toolbar{display:flex;align-items:center;gap:.4rem;flex-wrap:wrap;}
.agent-board-toolbar>.field{height:1.9rem;}
.agent-thumb{width:3rem;height:3rem;flex:none;object-fit:cover;border:1px solid var(--border);border-radius:var(--radius-sm);background:var(--panel-2);}
.agent-ref-thumb{display:block;width:4rem;height:4rem;margin-top:.35rem;object-fit:cover;border:1px solid var(--border);border-radius:var(--radius-sm);background:var(--panel-2);}
.agent-ref-preview{display:block;max-width:min(100%,18rem);max-height:10rem;object-fit:contain;border:1px solid var(--border);border-radius:var(--radius-sm);background:var(--panel-2);}
.agent-collapse-head{display:flex;align-items:center;justify-content:space-between;gap:.5rem;width:100%;padding:0;background:none;border:0;color:inherit;cursor:pointer;text-align:left;}
.agent-collapse-head:focus-visible{outline:2px solid var(--accent-2);outline-offset:2px;border-radius:var(--radius-sm);}
.agent-stat{cursor:pointer;text-align:left;color:inherit;}
.agent-stat:hover{border-color:var(--accent);}
.agent-stat:focus-visible{outline:2px solid var(--accent-2);outline-offset:2px;}
.agent-stat-on{border-color:var(--accent);box-shadow:0 0 0 2px var(--ring);}
.agent-auto-btn{display:inline-flex;align-items:center;gap:.4rem;}
.agent-auto-dot{width:.45rem;height:.45rem;border-radius:50%;flex:none;background:var(--muted);}
.agent-auto-on{border-color:var(--accent);}
.agent-auto-on .agent-auto-dot{background:var(--ok);}
"""


def esc(t):
    return re.sub(r"([:\[\]\.()])", r"\\\1", t)


def extract_tokens(src):
    tokens = set()
    # plain class="..." (lookbehind excludes :class= / x-bind:class=)
    for m in re.finditer(r'(?<![\w:-])class="([^"]*)"', src):
        tokens.update(m.group(1).split())
    # :class="..." bindings: drop comparison literals (==='dark'), then take
    # the remaining quoted strings as candidate class names
    for m in re.finditer(r':class="([^"]*)"', src):
        expr = re.sub(r"={2,3}'[^']*'", "", m.group(1))
        for q in re.finditer(r"'([^']*)'", expr):
            tokens.update(q.group(1).split())
    return tokens


def main():
    src = HTML.read_text(encoding="utf-8")
    tokens = extract_tokens(src)
    unmapped = []
    rules = []
    for t in sorted(tokens):
        if t in BASE:
            continue
        if t not in UTILS:
            unmapped.append(t)
            continue
        v = UTILS[t]
        if isinstance(v, tuple) and v[0].startswith("@media"):
            media, body = v
            rules.append(f"{media}{{.{esc(t)}{{{body}}}}}")
        elif isinstance(v, tuple) and v[0] == "hover":
            rules.append(f".{esc(t)}:hover{{{v[1]}}}")
        elif isinstance(v, tuple) and v[0] == "space":
            rules.append(f".{esc(t)}{v[1]}")
        else:
            rules.append(f".{esc(t)}{{{v}}}")
    css = BASE_CSS + "\n/* ===== generated utilities (scripts/gen_ui_css.py) ===== */\n" + "\n".join(rules) + "\n"
    if "--check" in sys.argv:
        print(f"tokens={len(tokens)} rules={len(rules)}")
        if unmapped:
            print("UNMAPPED:", unmapped)
            sys.exit(1)
        on_disk = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
        if on_disk != css:
            print("STALE: ui/static/app.css differs from generated output; rerun gen_ui_css.py")
            sys.exit(1)
        print("OK")
        return
    OUT.write_text(css, encoding="utf-8")
    print(f"wrote {OUT} ({len(css)} bytes), {len(rules)} utility rules"
          + (f", UNMAPPED: {unmapped}" if unmapped else ""))


if __name__ == "__main__":
    main()
