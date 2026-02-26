# LEGION Skills Manifest

> **Registry:** `adzry/LEGION-SKILLS-REGISTRY`  
> **Platform:** LEGION Intelligence Platform v2.0  
> **Operator:** adzry  
> **Last updated:** 2026-02-26

---

## Agent Index

| Agent ID | Name | Cell | Script | Status |
|----------|------|------|--------|--------|
| AG-20 | ATLAS | Intel | *(MCP server — legion-intel)* | ✅ Active |
| AG-21 | GHOST | Intel | *(MCP server — legion-intel)* | ✅ Active |
| AG-22 | SPIDER | Intel | *(MCP server — legion-intel)* | ⚠️ Requires SpiderFoot |
| AG-23 | WIRE | Intel | *(MCP server — legion-intel)* | ✅ Active |
| AG-24 | REAPER | Intel | `scripts/reaper.py` | ✅ Active |
| AG-25 | STACK | Intel | `scripts/stack.py` | ✅ Active |
| AG-26 | FEATURE | Intel | `scripts/feature.py` | ✅ Active |
| AG-10 | AEGIS | Offense | *(MCP server — legion-offense)* | ⚠️ Requires Ghidra |
| AG-11 | HAVOC | Offense | *(MCP server — legion-offense)* | ⚠️ Requires Metasploit |
| AG-12 | PROBE | Offense | *(MCP server — legion-offense)* | ✅ Active (Nuclei) |
| AG-13 | INJECT | Offense | *(MCP server — legion-offense)* | ✅ Active (SQLMap) |
| AG-14 | FORGE | Offense | *(MCP server — legion-offense)* | ✅ Active (Hashcat) |
| AG-30 | ORACLE | AI/Synth | *(MCP server — legion-ai)* | ✅ Active |
| AG-31 | CANVAS | AI/Synth | *(MCP server — legion-ai)* | ✅ Active |
| AG-32 | HERALD | AI/Synth | *(MCP server — legion-ai)* | ✅ Active |
| AG-40 | SENTINEL | Support | `scripts/sentinel.py` | ✅ Active |
| AG-41 | SCRIBE | Support | `scripts/scribe.py` | ✅ Active |

---

## Script Registry

### `scripts/reaper.py` — REAPER (AG-24)
Web scraper and DOM analyzer. Playwright (JS-rendered) with httpx fallback.  
Outputs: meta tags, links, forms, API hints, tech stack signals, network requests.  
**Invoke:** `python reaper.py <url> [--shallow]`  
**Deps:** `playwright`, `beautifulsoup4`, `lxml`, `httpx`

### `scripts/stack.py` — STACK (AG-25)
Tech stack fingerprinter. Signature DB covering 50+ frameworks, databases, auth providers, hosting.  
Outputs: categorized stack, architecture summary string.  
**Invoke:** `python reaper.py <url> | python stack.py --stdin` or `python stack.py <url>`  
**Deps:** `httpx`

### `scripts/feature.py` — FEATURE (AG-26)
Product feature extractor. Detects auth, social, content, monetization, admin patterns.  
Generates Agent Battalion compatible build spec with `agent_battalion_prompt`.  
**Invoke:** `python feature.py <url>` or pipe from STACK  
**Deps:** stdlib only

### `scripts/sentinel.py` — SENTINEL (AG-40)
Autonomous monitoring daemon. DNS delta, subdomain delta, port delta.  
Alerts to Redis `legion:sentinel:alerts` + KG `analysis_report` nodes.  
**Invoke:** `python sentinel.py --daemon` | `--run-once` | `--add-target <domain>`  
**Deps:** `requests`, `redis`  
**Service:** Register with NSSM — `nssm install legion-sentinel python sentinel.py --daemon`

### `scripts/scribe.py` — SCRIBE (AG-41)
PDF report generator. WeasyPrint HTML→PDF with LEGION branding.  
HTMLfallback if GTK3 not installed.  
**Invoke:** `python scribe.py --kg-url http://localhost:8100 [--mission-id <id>] [--format executive|technical|markdown]`  
**Deps:** `requests`, `weasyprint` (optional, for PDF), GTK3 runtime

### `scripts/apply_schema.ps1` — Neo4j Constraint Bootstrap
Applies Neo4j constraints + indexes via direct bolt HTTP.  
**Invoke:** `pwsh apply_schema.ps1`

### `scripts/phase2_schema.ps1` — KG API Schema Bootstrap
Applies Neo4j constraints + indexes via KG API `/query` endpoint.  
**Invoke:** `pwsh phase2_schema.ps1`

### `scripts/generate_intel_report.py` — INTELLIGENCE_REPORT_v1
Graph-traversal sourced intelligence PDF. Hardcoded KG data snapshot.  
Outputs to `builds/reports/INTELLIGENCE_REPORT_v1_<timestamp>.pdf`.  
**Deps:** `weasyprint`, GTK3 runtime

### `scripts/verify_pdf.py` — SCRIBE PDF Verification
Tests WeasyPrint + GTK3 DLL loading. Renders a test PDF to `builds/reports/scribe_verify.pdf`.  
**Invoke:** `python verify_pdf.py`

---

## Pipeline Chains

```
Full Site Intel:   REAPER → STACK → FEATURE → KG write → ORACLE analysis
Recon Mission:     ATLAS  → REAPER → PROBE → ORACLE → SCRIBE report
Monitoring:        SENTINEL daemon → delta alert → Redis → KG alert node
Report Gen:        SCRIBE --kg-url http://localhost:8100 → PDF/HTML
```

---

## Dependencies Summary

```bash
pip install playwright beautifulsoup4 lxml httpx requests redis weasyprint
playwright install chromium
```

GTK3 Runtime (Windows, for SCRIBE PDF):  
https://github.com/tschoonj/GTK-for-Windows-Runtime-Environment-Installer
