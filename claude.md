# YOLO Labeling Tool — project rules

This file holds the project's code rules for every agent (Claude, Codex, OpenCode). Version history: docs/CHANGELOG.md.
Start with `AGENTS.md`: session-start reading list (project memory in `hafiza/`), hard limits, agent roles,
token rules, test command and report skeleton live there and are not repeated here.

## Project Goal

This project is a professional YOLO labeling application.

Always improve the existing implementation.

Never rewrite working features.

---

## Documentation Rules

Every completed task must update the documentation.

If a bug is fixed:
→ update docs/BUG_HISTORY.md

If a feature is added:
→ update docs/FEATURES.md

If behavior changes:
→ update docs/CHANGELOG.md

If new known issues are found:
→ update docs/KNOWN_ISSUES.md

If future work appears:
→ update docs/TODO.md

If architecture changes:
→ update docs/ARCHITECTURE.md

If tests are added or modified:
→ update docs/TESTING.md

Documentation is part of the task.
A task is NOT complete until the related documentation has been updated.

# Development Rules

- Analyze before coding.
- Search before reading; read only files related to the current task (details: `AGENTS.md`, "Token tasarrufu").
- Keep edits as small as possible.
- Reuse existing code.
- Do not duplicate functionality.
- Preserve backward compatibility.

---

# Project Structure (layered, refactor 2026)

- Start the app from the project root: python run.py (python app.py is a thin launcher with the same options). The Flask app is built by backend.create_app().

- Layers: backend/api (Flask Blueprints, HTTP only) -> backend/servisler (logic) -> backend/depolama (disk paths, read/write) -> backend/utils (pure helpers, no project imports). backend/cekirdek (config, durum, yetki) can be imported from every layer and imports only utils.

- Shared server state lives in backend/cekirdek/durum.py: always use `from backend.cekirdek import durum as st` and `st.CFG`, `st.DURUM`; never `from backend.cekirdek.durum import DURUM`.

- URLs must not change: never give a Blueprint a url_prefix. Endpoint names are `<blueprint>.<function>`; endpoints a labeler (etiketçi) may call are listed by full name in ETIKETCI_UCLARI (backend/cekirdek/yetki.py). A new labeler endpoint must be added there, otherwise it returns 403.

- Workers (backend/isciler) run as separate processes: python -m backend.isciler.<name> with cwd = project root. They must never import backend.cekirdek.durum, backend.api or Flask.

- Every folder has a README.md (what it is for, files, dependencies, pitfalls). Update it when the folder changes.

- Tests: patch moved helpers with the yama fixture (testler/conftest.py), not monkeypatch.setattr(app, ...).

---

# Things that must NEVER break

- Image loading
- Label loading
- Label saving
- Undo / Redo
- Video Preview
- YOLO Export
- Dataset Manager
- Training
- SAHI
- Active Learning
- XAI

---

# UI Rules

The v5.7 design system (frontend/tasarim.css + frontend/tasarim.js) was approved by the user. The frontend/ folder is served at the /static/... URL.
Build new UI with its tokens and components (.blok, .olcu, .ray, .bos-durum); do not add new inline styles.
Keep element ids stable: JavaScript and tests depend on them.
Do not change the Etiketleme (labeling) screen layout unless requested.
Only improve requested areas.

UI texts and explanations must be general (any video/dataset), not drone-specific: do not use drone examples ("drone hızlı dönerken", "drone havada asılı kaldıysa" etc.). Explain each method in plain Turkish for MYO students.
When a demo or screen shows model output, also show how it compares with the existing labels (correct / wrong / missed), never only a raw box count; and show which model produced it.

---

# Coding Style

Prefer modifying existing functions.

Avoid creating duplicate helper functions.

Avoid global variables.

Keep functions small.

Write readable code.

---

# Debug Rules

Find the root cause.

Do not hide errors.

Do not add temporary fixes.

Explain why the bug happened.

Fix the actual cause.

---

# Performance Rules

Avoid unnecessary loops.

Avoid repeated JSON serialization.

Avoid unnecessary DOM updates.

Avoid unnecessary image loading.

Use caching when appropriate.

---

# Token Optimization

The token rules are written once, in `AGENTS.md` ("Token tasarrufu"). What to report: "Response Format" below.

---

# Before Writing Code

1. Search
2. Analyze
3. Explain
4. Edit
5. Test

Never skip analysis.

---

# Testing

Run affected tests first.

Run full test suite only after successful changes.

Do not claim success without testing.

Test commands for this machine: `AGENTS.md` ("Proje komutları").

---

# Safety

Never delete user files.

Never modify labels unless requested.

Never modify images unless requested.

Never overwrite datasets.

Always preserve user data.

The user's hard limits (no permanent delete, no commit/push without request, read-only data folders, no long
training, no uploads): `AGENTS.md` ("Kesin sınırlar"); full text with sources in `hafiza/07-ajan-calisma-duzeni.md` §4.

---

# Video Preview Rules

Video preview must NEVER:

- write new labels
- modify labels
- run YOLO inference
- change dataset

Only visualize existing labels.

---

# Active Learning Rules

Do not generate fake confidence.

If uncertain, say uncertain.

Explain why a sample is recommended.

---

# Response Format

Keep responses short.

Return:

Modified files

Reason

Tests

Remaining issues

Do not generate long reports unless requested.

When a report is requested (sub-agent task, night / unattended work), use the report skeleton in `AGENTS.md`
("Rapor iskeleti").
