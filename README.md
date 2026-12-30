# Creative Studio — Free Local AI Media Workspace

[English](README.md) | [Bahasa Indonesia](README.id.md)

[![CI](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml/badge.svg)](https://github.com/hoomantch/creative-studio/actions/workflows/ci.yml)

Creative Studio is a Windows-first, local-first workspace for AI-assisted image editing, video processing, and motion graphics. It combines a local web interface with existing media tools and a resource manager.

> **Project status:** This repository is under active development. Some components are implemented, some are foundations for planned workflows, and some roadmap items are not implemented yet. Read the documentation and current code before relying on a capability.

## What it contains

- **Image editing:** ComfyUI workflows built around Qwen-Image-Edit, plus local image adjustments.
- **Video tools:** FFmpeg-based operations for clips, scene detection, transitions, audio, subtitles, and related processing.
- **Motion graphics:** HyperFrames-based project scaffolding and rendering.
- **Local web UI:** A browser interface served on `127.0.0.1:8765`, with Indonesian and English UI strings.
- **Resource management:** A controlled path for resource-intensive jobs, designed to coordinate with the local AI runtime.
- **Agent foundations:** Registry, task, policy, and tool-gateway components are being developed toward supervised multi-agent workflows. Do not assume a complete autonomous pipeline is available.

## Requirements and environment

The project targets **Windows 11**. Python and Node.js are used by different parts of the project. Exact versions, local asset paths, and optional runtime requirements can change; consult [Architecture and Operations](documentation/ARSITEKTUR-DAN-OPERASI.md) and the relevant setup scripts.

Large runtime assets—such as model weights, ComfyUI environments, FFmpeg distributions, HyperFrames dependencies, generated media, and user projects—are not intended to be committed to Git.

## Quick start

From the repository root:

```bat
:: Run the lightweight project self-test
scripts\selftest.cmd

:: Start the local Studio web UI
scripts\studio-ui.cmd
```

Then open:

```
http://127.0.0.1:8765
```

These commands do not install missing models or runtime dependencies. Review the setup and operational documentation before running resource-intensive jobs.

## Documentation

| Topic | English | Bahasa Indonesia |
|---|---|---|
| Documentation index | [Documentation](documentation/README.md) | [Indeks dokumentasi](documentation/README.id.md) |
| Architecture and operations | [English](documentation/ARSITEKTUR-DAN-OPERASI.en.md) | [Arsitektur dan operasi](documentation/ARSITEKTUR-DAN-OPERASI.md) |
| API and data contracts | [English](documentation/API-DAN-KONTRAK-DATA.en.md) | [Bahasa Indonesia](documentation/API-DAN-KONTRAK-DATA.md) |
| Test results and benchmarks | [English](documentation/HASIL-UJI-DAN-BENCHMARK.en.md) | [Hasil uji dan benchmark](documentation/HASIL-UJI-DAN-BENCHMARK.md) |
| Development plan | [English](documentation/RENCANA-PENGEMBANGAN.en.md) | [Bahasa Indonesia](documentation/RENCANA-PENGEMBANGAN.md) |
| Master audit and roadmap | [English](documentation/Master-Audit-dan-Roadmap.en.md) | [Master audit dan roadmap](documentation/Master-Audit-dan-Roadmap.md) |
| Visual references | [English](documentation/REFERENSI-VISUAL.en.md) | [Bahasa Indonesia](documentation/REFERENSI-VISUAL.md) |
| Multi-agent architecture | [English](documentation/MULTI-AGENT-ARCHITECTURE.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-ARCHITECTURE.id.md) |
| Multi-agent audit | [English](documentation/MULTI-AGENT-AUDIT.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-AUDIT.id.md) |
| Multi-agent roadmap | [English](documentation/MULTI-AGENT-ROADMAP.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-ROADMAP.id.md) |
| Multi-agent security | [English](documentation/MULTI-AGENT-SECURITY.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-SECURITY.id.md) |
| Multi-agent test plan | [English](documentation/MULTI-AGENT-TEST-PLAN.md) | [Bahasa Indonesia](documentation/MULTI-AGENT-TEST-PLAN.id.md) |

The language labels describe the current state of each document, not a promise that an unfinished translation is complete. The documentation index tracks the translation work.

## Safety and privacy principles

- Local processing is the preferred path.
- Do not send prompts, files, or project context to an external provider unless the user explicitly approves that data transfer.
- Resource-intensive jobs must follow the project's Resource Manager workflow.
- Do not stop, restart, pause, or unload a running local model as an incidental part of a test.
- Do not overwrite source media by default; keep generated outputs separate.
- Treat the agent policy and tool gateway as enforcement boundaries. A model-generated plan is not authorization to execute an action.

See [Multi-Agent Security](documentation/MULTI-AGENT-SECURITY.md) for the intended agent safety model.

## Development

- Keep changes small and reviewable.
- Verify behavior against the current source code; do not treat mockups or roadmap entries as implemented features.
- Prefer static checks and isolated tests before runtime integration tests.
- Do not run GPU-heavy benchmarks or interrupt an active local model without explicit approval.
- Submit changes through a branch and pull request. Do not bypass repository branch protection.

## License

This project is licensed under the [MIT License](LICENSE).
