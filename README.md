# 🔱 LEGION-SKILLS-REGISTRY

> **LEGION Cybersecurity Intelligence Platform — Core Script Library**  
> Agent Battalion: AG-20 through AG-41 | Production-Grade | Battle-Tested

---

## Overview

This registry contains the core Python and PowerShell scripts that power the **LEGION Intelligence Platform** — a multi-cell cybersecurity framework combining OSINT, recon, vulnerability scanning, autonomous monitoring, and AI-synthesized reporting.

All scripts are designed to work standalone or piped together in LEGION's multi-agent pipeline, coordinated by OMEGA mission planner via MCP.

---

## 🗂️ Script Index

| File | Agent ID | Cell | Role |
|------|----------|------|------|
| `reaper.py` | AG-24 | Intel | Web scraper + DOM analyzer |
| `stack.py` | AG-25 | Intel | Tech stack fingerprinter |
| `feature.py` | AG-26 | Intel | AI feature extractor + build spec generator |
| `sentinel.py` | AG-40 | Defense | Autonomous monitoring daemon + delta alerts |
| `scribe.py` | AG-41 | AI/Synth | Professional PDF intelligence report generator |
| `generate_intel_report.py` | AG-41 | AI/Synth | Graph-traversal sourced PDF report (WeasyPrint) |
| `verify_pdf.py` | — | Utility | WeasyPrint + GTK3 DLL verification |
| `apply_schema.ps1` | — | Infrastructure | Neo4j constraints + indexes (Phase 1) |
| `phase2_schema.ps1` | — | Infrastructure | Neo4j schema via KG API (Phase 2) |

---

## 🏗️ Architecture

```
LEGION INTEL PIPELINE
─────────────────────
REAPER (AG-24)
  └─► STACK (AG-25)
        └─► FEATURE (AG-26)
              └─► BUILD CELL (Agent Battalion)

LEGION DEFENSE
──────────────
SENTINEL (AG-40)
  ├─► Redis pub/sub alerts
  ├─► Neo4j KG delta writes
  └─► crt.sh + nmap passive recon

LEGION SYNTHESIS
────────────────
SCRIBE (AG-41)
  ├─► WeasyPrint HTML→PDF
  ├─► KG-sourced data
  └─► Risk scoring engine
```

---

## ⚡ Quick Start

```bash
# 1. Full site analysis pipeline
python reaper.py https://example.com | python stack.py --stdin | python feature.py --stdin

# 2. Autonomous monitoring daemon
python sentinel.py --add-target example.com
python sentinel.py --daemon --interval 3600

# 3. Generate PDF report from KG
python scribe.py --kg-url http://localhost:8100 --format executive

# 4. Apply Neo4j schema
powershell -ExecutionPolicy Bypass -File apply_schema.ps1
```

---

## 🔗 LEGION Ecosystem

- **KG API**: `http://localhost:8100` — Neo4j Knowledge Graph REST layer
- **Neo4j Browser**: `http://localhost:7474`
- **LEGION Dashboard**: `http://localhost:8200`
- **Redis**: `redis://localhost:6379` — Alert pub/sub + state queues
- **Ollama**: `http://localhost:11434` — Local LLM for ORACLE analysis

---

## 📋 Requirements

```
pip install playwright beautifulsoup4 httpx requests redis weasyprint
npx playwright install chromium
```

For PDF generation on Windows: [GTK3 Runtime](https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer)

---

*LEGION EVOLVE v2 — OMEGA Mission Planner Architecture*  
*Operator: adzry | Registry: OMEGA-SYNC-001*
