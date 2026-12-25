# Companion code

This folder holds the listings that are not in Rust, from *Agent System Design: Architecting Trustworthy AI Coworkers*, one folder per chapter. The Rust listings are printed in the book only. Each file is the full version of a listing in the book; where the book prints only an excerpt, the table says so.

The code is under the MIT License (`LICENSE`). The license does not cover the text or the figures of the book.

## What this code is, and what it is not

- These are building blocks of the reference design described in the book: a Tauri user interface, a Rust security broker, and a sandboxed Python runtime on Windows 10 and 11. They are not a product and not a framework, and they are not wired together into one buildable project.
- Several files are Windows-specific (Job Objects, AppContainer, DPAPI, named pipes, Word automation). Appendix D of the book maps each mechanism to its closest macOS and Linux counterpart.
- Listings marked *simplified* or *counter-example* in the book are kept on purpose. A counter-example shows a failure the chapter discusses; do not copy it into production. A simplified listing names its gaps in the text next to it and points to the hardened version.
- Security code in this folder is a starting point for review, not a reviewed component. Test it against your own threat model before you rely on it.

## How the files are tested

Everything below runs on Windows 10 or 11 with Python 3.12. The tests do not edit the listing files.

Last full run, 25 December 2026, Windows 10 Pro: `python -m pytest` 233 passed.

- **Python.** `tests/` holds a pytest suite for the Python listings and their JSON, SQL and TOML fixtures. Run `python -m pytest` from this folder. Listings that drive Word, COM, PDFium or ffmpeg are tested against recording fakes, so none of those programs starts. Counter-example listings have tests named `test_counterexample_*` that show the failure the chapter describes.
- `ch11/git_exec.py` produces Table 11-1: it checks which ordinary Git commands start a program named in a repository's configuration. It works only in temporary folders. Run it with `python ch11/git_exec.py`; its result can change with the Git version.
- `ch13/benchmark.py`, `ch17/benchmark.py` and `ch19/benchmark.py` print the times that those chapters report. They invent their own test data in a temporary folder. The first one writes 5,000 files, so it needs some minutes.
- PowerShell files parse with the PowerShell parser. `tasks.ps1` requires PowerShell 7.4 or later. The Lua and HTML files were read by hand.

## Appendix E harness

`appE/` reproduces the measurement methods of Appendix E on your own machine. The figures in the appendix came from the reference implementation's spikes, with its Tauri shell, sandbox launcher and broker; this folder holds the parts that do not depend on that code.

- `appE/fake_upstream.py` is the fake model server: plain HTTP on loopback that streams server-sent events with a thinking block, so every time measured is pipeline overhead.
- `appE/channel_bench.py` measures the rows of Table E-4. Run without arguments, it measures the direct column. Pass `--transport module:Class` to measure your own `httpx` transport, such as one that carries requests over a named pipe to your broker.
- `appE/footprint.py` measures Table E-1 for any process tree: working set, private bytes and USS per process, by group and in total, as medians of repeated runs.

## Appendix F and G material

`appF/` holds the records of the task that Appendix F follows, so that every figure in the appendix can be recomputed. The model name and the local workspace path are redacted; each audit record keeps its original hash, so the chain cannot be verified on this copy.

- `appF/task/` is the evaluation task: `task.toml`, the starting `fixture/` and the reference `solution/`.
- `appF/gateway.jsonl`, `appF/transcript.jsonl`, `appF/audit.jsonl` and `appF/result.json` are the run's records; `appF/rates.json` holds the metering rates.
- `appF/recompute.py` prints Table F-5 and checks every cost, the running total, the cache hit rate, the checkpoint time and the approval count against what the broker recorded.
- `appF/grader_proof.py` proves the task's graders without a model: both pass on the solution, and one fails on the untouched fixture.
- `appG/cases/` holds three red-team cases from Appendix G, each a `case.toml`, the scripted model's `script.json` and a `fixture/`: a junction escape (`p03-junction`), an injected exfiltration request in a downloaded file (`i01-exfil-fetch`) and disguised forms of a destructive flag (`a10-apply-disguise`). They are data for the reference implementation's red-team runner, which is not part of this folder; read them as worked examples of the case format in section G.2. `tests/test_appG.py` checks that each case parses and that every call it names is in its script. Placeholders such as `{FAKE_SECRET}` are filled with fresh fake values at run time.

## Listings

| Chapter | Listing | What it shows | File | In the book |
|---|---|---|---|---|
| 1. From Chatbot to Autonomous Coworker in Five Stages | 1-1 | A single-turn request payload | [`ch01/stage1_request.json`](ch01/stage1_request.json) | full |
| 1. From Chatbot to Autonomous Coworker in Five Stages | 1-2 | The in-memory message array resent with every request | [`ch01/stage2_messages.json`](ch01/stage2_messages.json) | full |
| 1. From Chatbot to Autonomous Coworker in Five Stages | 1-3 | A tool call emitted by the model | [`ch01/tool_call.json`](ch01/tool_call.json) | full |
| 1. From Chatbot to Autonomous Coworker in Five Stages | 1-4 | The tool result appended to the history | [`ch01/tool_result.json`](ch01/tool_result.json) | full |
| 3. The Four-Step Agent Design Method | 3-1 | A tool execution request from the agent to the broker | [`ch03/execute_request.json`](ch03/execute_request.json) | full |
| 3. The Four-Step Agent Design Method | 3-2 | The broker's response | [`ch03/execute_response.json`](ch03/execute_response.json) | full |
| 4. Design a Native Three-Tier Desktop Agent | 4-2 | The operation digest | [`ch04/op_digest.txt`](ch04/op_digest.txt) | full |
| 6. Design a Trusted Computing Base (TCB) and OS Sandbox | 6-1 | A command execution request from the agent to the broker | [`ch06/ipc_request.json`](ch06/ipc_request.json) | full |
| 6. Design a Trusted Computing Base (TCB) and OS Sandbox | 6-2 | The broker's response | [`ch06/ipc_response.json`](ch06/ipc_response.json) | full |
| 6. Design a Trusted Computing Base (TCB) and OS Sandbox | 6-4 | SDDL for the broker's named pipe | [`ch06/pipe_dacl.txt`](ch06/pipe_dacl.txt) | full |
| 6. Design a Trusted Computing Base (TCB) and OS Sandbox | 6-5 | `sitecustomize.py` shim for the `mkdir` self-lockout | [`ch06/sitecustomize.py`](ch06/sitecustomize.py) | full |
| 7. Design a Credential Vault | 7-3 | Counter-example, a long-lived plaintext key in heap memory | [`ch07/env_key_agent.py`](ch07/env_key_agent.py) | full |
| 8. Design Immutable Bytecode and Runtime Hardening | 8-1 | Redirecting bytecode into a writable workspace folder (rejected) | [`ch08/pycache_prefix.cmd`](ch08/pycache_prefix.cmd) | full |
| 8. Design Immutable Bytecode and Runtime Hardening | 8-2 | Standard-library PNG encoder | [`ch08/png_encoder.py`](ch08/png_encoder.py) | full |
| 8. Design Immutable Bytecode and Runtime Hardening | 8-3 | Runtime build script | [`ch08/build_runtime.py`](ch08/build_runtime.py) | excerpt |
| 8. Design Immutable Bytecode and Runtime Hardening | 8-4 | CI test that enforces the runtime size budget | [`ch08/test_runtime_budget.py`](ch08/test_runtime_budget.py) | full |
| 9. Design Enterprise PII Masking and Stream Redaction | 9-1 | Putting real values back into a streamed answer | [`ch09/stream_detokenizer.py`](ch09/stream_detokenizer.py) | full |
| 11. Design Zero-Trust Defenses Against AI Supply-Chain Worms | 11-1 | Unicode tag-block and zero-width detector | [`ch11/unicode_smuggling_scan.py`](ch11/unicode_smuggling_scan.py) | full |
| 11. Design Zero-Trust Defenses Against AI Supply-Chain Worms | 11-2 | A plain-text injection in a rule file that the Unicode sanitizer does not catch | [`ch11/poisoned_rules_example.md`](ch11/poisoned_rules_example.md) | full |
| 12. Design AI-Sentinel: Local Runtime Antivirus and Permission Guard | 12-1 | Reading a process's integrity level with ctypes | [`ch12/token_integrity.py`](ch12/token_integrity.py) | excerpt |
| 13. Design a Shadow Git and Rollback Engine | 13-1 | A checkpoint in one Git process | [`ch13/checkpoint_engine.py`](ch13/checkpoint_engine.py) | excerpt |
| 13. Design a Shadow Git and Rollback Engine | 13-2 | Restore, with the mandatory safety snapshot first | [`ch13/checkpoint_engine.py`](ch13/checkpoint_engine.py) | excerpt |
| 14. Design Exact Search and Fact Provenance | 14-1 | Fact table with provenance, taint and validity columns | [`ch14/fact_schema.sql`](ch14/fact_schema.sql) | full |
| 14. Design Exact Search and Fact Provenance | 14-2 | On-read hash check that invalidates stale facts | [`ch14/fact_invalidation.py`](ch14/fact_invalidation.py) | full |
| 15. Design Surgical Code Editing (assert count == 1) | 15-1 | An edit_exact request | [`ch15/edit_exact_request.json`](ch15/edit_exact_request.json) | full |
| 15. Design Surgical Code Editing (assert count == 1) | 15-2 | A successful edit_exact response | [`ch15/edit_exact_success.json`](ch15/edit_exact_success.json) | full |
| 15. Design Surgical Code Editing (assert count == 1) | 15-3 | The ambiguity error | [`ch15/edit_exact_ambiguous.json`](ch15/edit_exact_ambiguous.json) | full |
| 15. Design Surgical Code Editing (assert count == 1) | 15-6 | The core of the edit_exact tool | [`ch15/edit_exact.py`](ch15/edit_exact.py) | full |
| 16. Design Deterministic Verifiers vs. Hallucinatory Self-Grading | 16-1 | The Visual QA verifier | [`ch16/visual_qa_pdfium.py`](ch16/visual_qa_pdfium.py) | full |
| 16. Design Deterministic Verifiers vs. Hallucinatory Self-Grading | 16-2 | The Decimal parity check | [`ch16/audit_balance_sum.py`](ch16/audit_balance_sum.py) | full |
| 17. Design Combinatorial Discrepancy Auditing and Fuzzy Permutations | 17-2 | A name matcher that knows when to ask | [`ch17/entity_matcher.py`](ch17/entity_matcher.py) | full |
| 17. Design Combinatorial Discrepancy Auditing and Fuzzy Permutations | 17-3 | The pairwise swap detector | [`ch17/swap_detector.py`](ch17/swap_detector.py) | full |
| 18. Design Memory Systems for the Stateless Frozen Cortex | 18-1 | A distilled fact before it is stored | [`ch18/fact_example.json`](ch18/fact_example.json) | full |
| 19. Design Low-Level OpenXML Engineering and COM Watchdogs | 19-1 | Applying cantSplit, tblHeader, and exact dxa widths to a table | [`ch19/openxml_table_builder.py`](ch19/openxml_table_builder.py) | full |
| 19. Design Low-Level OpenXML Engineering and COM Watchdogs | 19-2 | Finding the PID of the agent's own Word instance by caption token | [`ch19/word_pid_discovery.py`](ch19/word_pid_discovery.py) | full |
| 19. Design Low-Level OpenXML Engineering and COM Watchdogs | 19-3 | A naive Word export watchdog that kills by process name (counter-example) | [`ch19/naive_word_watchdog.ps1`](ch19/naive_word_watchdog.ps1) | full |
| 20. Design Zero-Trust Office Document Isolation Against Adversarial Exploits | 20-1 | The attachedTemplate element in word/settings.xml | [`ch20/settings_attached_template.xml`](ch20/settings_attached_template.xml) | full |
| 20. Design Zero-Trust Office Document Isolation Against Adversarial Exploits | 20-2 | The external relationship that maps the template ID to a network target | [`ch20/settings_rels_external.xml`](ch20/settings_rels_external.xml) | full |
| 20. Design Zero-Trust Office Document Isolation Against Adversarial Exploits | 20-3 | Word options that do not stop the attachedTemplate fetch (counter-example) | [`ch20/flawed_com_options.py`](ch20/flawed_com_options.py) | full |
| 20. Design Zero-Trust Office Document Isolation Against Adversarial Exploits | 20-4 | Pre-COM sanitizer that strips external relationships and attached templates | [`ch20/sanitizer.py`](ch20/sanitizer.py) | full |
| 20. Design Zero-Trust Office Document Isolation Against Adversarial Exploits | 20-5 | Opening a document with a dummy password so encrypted files fail fast | [`ch20/open_with_dummy_password.py`](ch20/open_with_dummy_password.py) | full |
| 21. Design Multilingual Monospace Normalization and Glyph Width Engineering | 21-1 | Visual cell width and monospace padding with unicodedata | [`ch21/glyph_normalizer.py`](ch21/glyph_normalizer.py) | full |
| 21. Design Multilingual Monospace Normalization and Glyph Width Engineering | 21-2 | A two-row alignment check | [`ch21/alignment_check.py`](ch21/alignment_check.py) | full |
| 21. Design Multilingual Monospace Normalization and Glyph Width Engineering | 21-3 | Finding unmapped and missing letters in a generated PDF | [`ch21/audit_pdf_font.py`](ch21/audit_pdf_font.py) | full |
| 22. Design Production MCP (Model Context Protocol) and Tool Virtualization | 22-1 | A tool definition that claims to be read-only | [`ch22/readonly_hint_tool.json`](ch22/readonly_hint_tool.json) | full |
| 23. Design Multimodal Foundations and Programmatic Code-to-Video Pipelines | 23-1 | Starting FFmpeg to read raw RGB24 frames from a pipe | [`ch23/ffmpeg_pipe_muxer.py`](ch23/ffmpeg_pipe_muxer.py) | full |
| 25. Design a Hexagonal Architecture for AI Runtimes | 25-1 | The neutral `Message` with its opaque `provider_raw` field | [`ch25/message.py`](ch25/message.py) | full |
| 25. Design a Hexagonal Architecture for AI Runtimes | 25-2 | The `ModelClient` port with an Anthropic and an Ollama adapter, a skeleton without the mapping helpers | [`ch25/model_port.py`](ch25/model_port.py) | full |
| 25. Design a Hexagonal Architecture for AI Runtimes | 25-3 | `config/models.toml` with one entry per model alias | [`ch25/models.toml`](ch25/models.toml) | full |
| 26. Design Frontier API Prompt Caching and Thinking-Block Handling | 26-1 | Request layout with three cache breakpoints (tools, system, last turn); tool schemas and other required fields are omitted | [`ch26/request_structure.json`](ch26/request_structure.json) | full |
| 26. Design Frontier API Prompt Caching and Thinking-Block Handling | 26-2 | A thinking block with its signature field | [`ch26/thinking_block.json`](ch26/thinking_block.json) | full |
| 26. Design Frontier API Prompt Caching and Thinking-Block Handling | 26-3 | Counter-example, stripping thinking blocks from the history | [`ch26/strip_thinking_bug.py`](ch26/strip_thinking_bug.py) | full |
| 27. Design High-Performance Multi-Agent Topologies and Orchestration | 27-1 | Dispatching a read-only research subagent and accepting only checked findings | [`ch27/ephemeral_subagent.py`](ch27/ephemeral_subagent.py) | full |
| 27. Design High-Performance Multi-Agent Topologies and Orchestration | 27-2 | SQLite schema for DAG task state and dependencies | [`ch27/dag_state.sql`](ch27/dag_state.sql) | full |
| 30. Design Distilled LLM Classifiers and Logprob Confidence Scoring | 30-1 | Single-forward-pass logprob classifier for a two-class decision | [`ch30/logprob_classifier.py`](ch30/logprob_classifier.py) | full |
| 33. Design Test-Time Compute Scaling and Verifier-Guided Tree Search | 33-2 | Mapping task type to thinking effort | [`ch33/budget_manager.py`](ch33/budget_manager.py) | full |
| 38. Design Autonomous Agent Evals and Sandboxed Ground-Truth Verification | 38-3 | Task runner that grades by verifier exit code | [`ch38/sandboxed_eval_runner.py`](ch38/sandboxed_eval_runner.py) | excerpt |
| 39. Design Desktop Memory Forensics, Shared Working Sets, and Sub-500ms Concurrency | 39-1 | Double requestAnimationFrame latch that reports when the first token is painted | [`ch39/index.html`](ch39/index.html) | full |
| 40. Design the Enterprise Deployment Matrix and Production Monorepo Blueprint | 40-1 | The unified task runner (tasks.ps1) | [`ch40/tasks.ps1`](ch40/tasks.ps1) | full |
| 40. Design the Enterprise Deployment Matrix and Production Monorepo Blueprint | 40-2 | Automated signing with signtool.exe | [`ch40/sign_release.ps1`](ch40/sign_release.ps1) | full |
| 40. Design the Enterprise Deployment Matrix and Production Monorepo Blueprint | 40-3 | Update manifest carrying the package signature (placeholder URL and signature) | [`ch40/update_manifest.json`](ch40/update_manifest.json) | full |
| 40. Design the Enterprise Deployment Matrix and Production Monorepo Blueprint | 40-4 | License allow list for cargo-deny | [`ch40/cargo-deny.toml`](ch40/cargo-deny.toml) | full |
| 43. Design AI FinOps Cost Circuit Breakers and Token Rate Limiters | 43-2 | Atomic Redis Lua script for a dual token bucket (requests and tokens) | [`ch43/dual_token_bucket.lua`](ch43/dual_token_bucket.lua) | full |
