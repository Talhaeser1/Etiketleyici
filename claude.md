\# YOLO Labeling Tool v5.6



\## Project Goal



This project is a professional YOLO labeling application.



Always improve the existing implementation.



Never rewrite working features.



\---





\## Documentation Rules



Every completed task must update the documentation.



If a bug is fixed:

→ update docs/BUG\_HISTORY.md



If a feature is added:

→ update docs/FEATURES.md



If behavior changes:

→ update docs/CHANGELOG.md



If new known issues are found:

→ update docs/KNOWN\_ISSUES.md



If future work appears:

→ update docs/TODO.md



If architecture changes:

→ update docs/ARCHITECTURE.md



If tests are added or modified:

→ update docs/TESTING.md



Documentation is part of the task.

A task is NOT complete until the related documentation has been updated.











\# Development Rules



\- Analyze before coding.

\- Search before reading files.

\- Read only files related to the current task.

\- Do not scan the entire project unless explicitly requested.

\- Keep edits as small as possible.

\- Reuse existing code.

\- Do not duplicate functionality.

\- Preserve backward compatibility.



\---



\# Things that must NEVER break



\- Image loading

\- Label loading

\- Label saving

\- Undo / Redo

\- Video Preview

\- YOLO Export

\- Dataset Manager

\- Training

\- SAHI

\- Active Learning

\- XAI



\---



\# UI Rules



The v5.7 design system (static/tasarim.css + static/tasarim.js) was approved by the user.

Build new UI with its tokens and components (.blok, .olcu, .ray, .bos-durum); do not add new inline styles.

Keep element ids stable: JavaScript and tests depend on them.

Do not change the Etiketleme (labeling) screen layout unless requested.

Only improve requested areas.



\---



\# Coding Style



Prefer modifying existing functions.



Avoid creating duplicate helper functions.



Avoid global variables.



Keep functions small.



Write readable code.



\---



\# Debug Rules



Find the root cause.



Do not hide errors.



Do not add temporary fixes.



Explain why the bug happened.



Fix the actual cause.



\---



\# Performance Rules



Avoid unnecessary loops.



Avoid repeated JSON serialization.



Avoid unnecessary DOM updates.



Avoid unnecessary image loading.



Use caching when appropriate.



\---



\# Token Optimization



Search before reading.



Read only relevant files.



Never scan the whole project.



Never print large code blocks.



Never summarize unchanged code.



Only report:



\- modified files

\- reason

\- tests

\- remaining issues



\---



\# Before Writing Code



1\. Search

2\. Analyze

3\. Explain

4\. Edit

5\. Test



Never skip analysis.



\---



\# Testing



Run affected tests first.



Run full test suite only after successful changes.



Do not claim success without testing.



\---



\# Safety



Never delete user files.



Never modify labels unless requested.



Never modify images unless requested.



Never overwrite datasets.



Always preserve user data.



\---



\# Video Preview Rules



Video preview must NEVER:



\- write new labels

\- modify labels

\- run YOLO inference

\- change dataset



Only visualize existing labels.



\---



\# Active Learning Rules



Do not generate fake confidence.



If uncertain, say uncertain.



Explain why a sample is recommended.



\---



\# Response Format



Keep responses short.



Return:



Modified files



Reason



Tests



Remaining issues



Do not generate long reports unless requested.

