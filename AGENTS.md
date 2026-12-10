<!-- fforge-init:begin v=1 hash=da6c28542282b1886efee702923055349da8da57b5ed86168d883c604ffe272e -->
# AGENTS.md — armored-core-recomp

> Agent context for this project. Keep this file short (40–60 lines) and always up to date.
> Full terminology reference: [FlowForge GLOSSARY](https://github.com/efreet111/FlowForge/blob/main/GLOSSARY.md)

---

## Overview

Recompilación source-level no oficial de **Armored Core (USA)** (`SCUS-94182`) para PC, construida
sobre el framework [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp). El repo aporta los
perfiles de arranque (stock, True Analogs, AC6 y teclado/ratón), el pipeline AOT que compila los
overlays FDAT desde el disco del jugador y las herramientas de análisis. **No incluye datos del
juego**: cada usuario aporta su propio dump legal. Fuera de alcance: otras regiones/revisiones,
paridad determinista con emulador y plataformas no verificadas (Windows/macOS).

---

## Tech Stack

- Language / runtime: C/C++ (runtime generado + framework) y Python 3 para tooling
- Framework: `psxrecomp` (submódulo; **no se modifica**) + SDL3
- Test runner: `unittest`/`pytest` para `tools/tests`; tests del framework en `psxrecomp/tests`
- Minimum version: Linux x86-64, Python 3.10+, git; CMake/Ninja/Clang (o el pack pinned del bootstrap)

---

## AI Agent Rules

- The human reviews and commits; the agent proposes.
- FlowForge checkpoints are mandatory: CKP-1 (spec), CKP-2 (plan), CKP-3 (verify).
- Documentation is updated in the same PR as the code.
- No architecture decision exists without an approved ADR in `docs/architecture/adr/`.
- Work in progress lives in `.ai-work/{slug}/`; `openspec/` is not used in this project.
- Read this file before reading memory or `.ai-work/` — AGENTS.md is the skill index.
- **No tocar `psxrecomp/`**: el trabajo específico del juego vive en este repo (scripts, configs, `src/`, `tools/`, `aot/`).
- **Nunca commitear datos del juego**: discos, BIOS, saves, capturas, `generated*/`, `build-*/`, `.cache/` ni `.ai-work/`.
- **Evidencia antes que suposiciones**: medir con el debug server, guardar el reporte y citar commit/rango.
- Los overlays AOT se generan del disco del jugador; no redistribuir código generado ni bytes del juego.
- `main` se mantiene estable; el trabajo va en ramas `feat/*` y el merge requiere aprobación humana.

---

## Build & Test Commands

```bash
# Build stock
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"

# Build KBM (True Analogs + AC6 + ratón/teclado)
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"

# Run
./run-kbm-controls.sh

# Test del tooling AOT (sin disco ni datos del juego)
python3 -m unittest discover -s tools/tests
# alternativa: python3 -m pytest tools/tests -q

# Debug server / medición
PSX_DEBUG_SERVER=1 ./run-kbm-controls.sh --disc "..." --debug-port 4370
python3 psxrecomp/tools/debug_client.py --port 4370 phase_profile window=60
```

---

## Documentation

| Topic | Path |
|-------|------|
| Getting started | `docs/GETTING_STARTED.md` |
| Running, controls, saves, BIOS | `docs/RUNNING.md` |
| Status and FAQ | `docs/STATUS_AND_FAQ.md` |
| True Analogs | `docs/TRUE_ANALOGS.md` |
| AC6 controls | `docs/AC6_CONTROLS.md` |
| Keyboard and mouse | `docs/KBM_CONTROLS.md` |
| AOT native overlays (FDAT) | `docs/AOT_OVERLAYS.md` |
| Framework docs index | `docs/FRAMEWORK_DOCS.md` |
| Legal and licenses | `docs/LEGAL.md` |
| RE evidence / analysis | `analysis/`, `aot/re/` |
| Active feature workspace | `.ai-work/{slug}/` (FlowForge; no versionado) |

---

## Skills

FlowForge skills used by this project (load them by path; this file is the index):

- `flowforge`
- `forge-discovery`
- `forge-arch`
- `forge-plan`
- `forge-dev`
- `forge-verify`
- `forge-memory`

<!-- fforge-init:fragments -->

## Python conventions

- **Environment**: a virtual environment per project (`.venv`); never install into the system
  interpreter.
- **Dependencies**: declared in `pyproject.toml`; `requirements.txt` only when the project is
  pinned for deployment.
- **Commands**: `python -m pytest`, `python -m mypy .`, `python -m ruff check .`.
- **Typing**: full annotations on public functions; `from __future__ import annotations` for
  forward references.
- **Do not commit** `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/` or build artifacts.

## Testing conventions

- **Red → green → refactor.** A failing test comes first; a change without a test is incomplete.
- **One behaviour per test**, named for the requirement it proves. Tag the requirement id in the
  test name or the nearest comment when a requirement exists.
- **Test pyramid**: many fast unit tests, few integration tests, end-to-end only for the critical
  paths.
- **Determinism**: no sleeps, no real network, no wall-clock or timezone dependence. Freeze time
  explicitly when time matters.
- **Coverage is a signal, not a goal**: cover the branches that carry risk, not every line.
- For advanced techniques (fixtures, property-based, contract, mutation) load the FlowForge
  `forge-dev-testing` skill before designing the suite.

## OpenCode agent instructions

This project is driven through OpenCode. Keep these rules when delegating.

- **Skills live in `~/.config/opencode/skills/`** (user scope, populated by `install-skills.sh`) and
  in `{repo}/skills/` when the FlowForge clone is the workspace. Load a skill by reading its
  `SKILL.md` before writing any code.
- **Subagent-first delegation.** FlowForge marks its skills `metadata.opencode/autoinvoke: false`,
  so they are never auto-invoked. The orchestrator (`flowforge`) delegates each phase to its
  subagent — `forge-discovery`, `forge-arch`, `forge-plan`, `forge-dev`, `forge-verify`,
  `forge-memory` — instead of answering inline.
- **Skill loading order** for any task: (1) this `AGENTS.md`, (2) the phase skill named in its index,
  (3) the specialised skill under `skills/<skill>/<topic>/SKILL.md` when the trigger matches.
- **Checkpoints are blocking.** CKP-0 through CKP-4 are surfaced to the human; never advance past a
  red checkpoint on your own.
- **Read the `## Memory Signal`** a subagent returns and hand it to `forge-memory`; never call
  memory tools to persist your own summary.
- Do not edit `AGENTS.md` by hand — re-run `/fforge-init` so the managed block stays consistent.

---

## ⚠️ DELEGATION RULES (CRITICAL)

These rules exist to prevent protocol violations. **Ignoring them is a serious error.**

### Rule 1: NEVER use `general` when a specialized agent exists

**INCORRECT (PROHIBITED):**
```kotlin
skill(id: "forge-dev")
// ❌ THEN:
subagent(agent: "general", prompt: "Aquí está el skill...")
// This bypasses forge-dev's protocols (Ralph Wiggum loop, Memory Signal, etc.)
```

**CORRECT:**
```kotlin
skill(id: "forge-dev")
// ✅ THEN:
subagent(agent: "forge-dev", prompt: "Implementa según plan.md")
```

### Rule 2: Map skills to agents exactly

| When you load this skill... | ...delegate to this agent |
|----------------------------|--------------------------|
| `forge-discovery` | `forge-discovery` |
| `forge-arch` | `forge-arch` |
| `forge-plan` | `forge-plan` |
| `forge-dev` | `forge-dev` |
| `forge-verify` | `forge-verify` |
| `forge-memory` | `forge-memory` |
| `flowdoc-assist` | `flowdoc-assist` |

### Rule 3: The agent name must match the skill name

The agent parameter in `subagent()` must equal the skill name (minus `forge-` or `flowdoc-` prefix if applicable, but prefer exact match).

### Rule 4: Self-check before delegating

Before calling `subagent()`, ask:
> "Am I using the specialized agent that matches the skill I just loaded?"

If the answer is anything other than "yes" → stop and fix it.

<!-- Generated by /fforge-init (FlowForge 1.1.0) on 2026-12-10 -->

<!-- fforge-init:end -->
