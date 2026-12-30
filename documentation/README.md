# Creative Studio Documentation

[English](README.md) | [Bahasa Indonesia](README.id.md)

This directory contains the project's technical documentation. The documents distinguish verified implementation from planned architecture and roadmap items. A design proposal or mockup is not evidence that a feature exists.

## Documentation map

| Document | Current language | Coverage |
|---|---|---|
| [Architecture and Operations](ARSITEKTUR-DAN-OPERASI.en.md) / [Indonesian](ARSITEKTUR-DAN-OPERASI.md) | English + Indonesian | Runtime architecture, local setup, operating rules, Resource Manager, workflows, UI, troubleshooting |
| [Test Results and Benchmarks](HASIL-UJI-DAN-BENCHMARK.en.md) / [Indonesian](HASIL-UJI-DAN-BENCHMARK.md) | English + Indonesian | Recorded test results, benchmark evidence, limitations, verification history |
| [API and Data Contracts](API-DAN-KONTRAK-DATA.en.md) / [Indonesian](API-DAN-KONTRAK-DATA.md) | English + Indonesian | HTTP endpoints, job schemas, persistent data, orchestrator contract |
| [Development Plan](RENCANA-PENGEMBANGAN.en.md) / [Indonesian](RENCANA-PENGEMBANGAN.md) | English + Indonesian | Product development phases, feature gaps, quality gates |
| [Master Audit and Roadmap](Master-Audit-dan-Roadmap.en.md) / [Indonesian](Master-Audit-dan-Roadmap.md) | English + Indonesian | Repository audit, verified gaps, staged roadmap |
| [AI Model Inventory](MODEL-INVENTORY.en.md) / [Indonesian](MODEL-INVENTORY.md) | English + Indonesian | Model roles, formats, integration status, supporting components, and planned models |
| [Visual References](REFERENSI-VISUAL.en.md) / [Indonesian](REFERENSI-VISUAL.md) | English + Indonesian | Reference mockups compared with the implemented UI |
| [Multi-Agent Architecture](MULTI-AGENT-ARCHITECTURE.md) / [Indonesian](MULTI-AGENT-ARCHITECTURE.id.md) | English + Indonesian | Target architecture; not a claim of a complete implementation |
| [Multi-Agent Audit](MULTI-AGENT-AUDIT.md) / [Indonesian](MULTI-AGENT-AUDIT.id.md) | English + Indonesian | Baseline audit of multi-agent foundations |
| [Multi-Agent Roadmap](MULTI-AGENT-ROADMAP.md) / [Indonesian](MULTI-AGENT-ROADMAP.id.md) | English + Indonesian | Incremental implementation stages and acceptance criteria |
| [Multi-Agent Security](MULTI-AGENT-SECURITY.md) / [Indonesian](MULTI-AGENT-SECURITY.id.md) | English + Indonesian | Least privilege, approval, consent, tool and resource safety |
| [Multi-Agent Test Plan](MULTI-AGENT-TEST-PLAN.md) / [Indonesian](MULTI-AGENT-TEST-PLAN.id.md) | English + Indonesian | Static, unit, mock integration, API/UI, and opt-in runtime test levels |
| [Reference Pack](references/PACK-README.md) | English | Design reference pack contents and usage |
| [Visual Reference Guide](references/VISUAL_REFERENCE_GUIDE.md) | English | Visual principles and mockup interpretation |

## Translation convention

- The top-level `README.md` and this index are maintained in English.
- Indonesian versions use the `.id.md` suffix: `README.id.md`.
- For technical documents, retain the existing filenames and add an English companion using the `.en.md` suffix. This avoids breaking existing links while translations are introduced.
- Keep both language versions semantically aligned. Do not translate code identifiers, CLI commands, endpoint paths, JSON keys, filenames, or literal error messages.
- Preserve warnings, limitations, dates, and implementation status. If a fact is uncertain or stale, mark it for verification instead of silently rewriting it.
- Update both indexes whenever a translation is added.
- English and Indonesian documents are equally authoritative. The source language of a document does not override the other version.

## Recommended reading order

1. Start with the repository [README](../README.md) or [README Indonesia](../README.id.md).
2. Read Architecture and Operations for environment and operational constraints.
3. Read API and Data Contracts before changing server or UI integrations.
4. Read Test Results and Benchmarks before making performance claims.
5. Read the Multi-Agent Architecture, Security, Roadmap, and Test Plan before extending agent execution.

## Documentation quality rules

- Separate **implemented**, **partially implemented**, **planned**, and **not implemented** capabilities.
- Include evidence paths or test names for implementation claims where practical.
- Never describe a mockup, prompt, roadmap entry, or design as a working feature.
- Avoid machine-specific paths and hardware details in general setup instructions. Put verified developer-machine observations in clearly labeled audit notes.
- Date benchmark and audit claims. Do not present historical test results as current CI status.
- Do not claim that runtime tests were performed unless they actually were.
