# MNEMOSYNE v0.4 — Cross-Model Experiential Inheritance Pilot
2026-12-31 (Taipei) | SHADOW | technical checks passed; model inference NOT_RUN.

## v0.3 audit
Recounted 150 saved per-item outputs: A=0/30, B=C=D=30/30, E=0/30, A/E each 30 abstentions. All five test arms used the same requested model; original report says no independent provider, no true token parity, five batched calls. Canonical observation payload 2881 bytes vs 503-byte rules (82.54% reduction), not token or compute savings. Original outputs were re-scored, not rerun; hashes and isolation not independently attested.

## Upstream source and adaptation
Source: https://github.com/poteto/brainmaxxing (MIT, Lauren Tan, 2026). Read all six skill files, both hook scripts/settings and sixteen principle files using GitHub. Original implementation here, no copied upstream code or private historical data.
- brain: inspectable versioned JSON; derived index, private raw events outside active prompt.
- reflect: route verified correction to operative data; unverified observations remain candidates.
- ruminate: offline history mining needs approved sources; this prototype uses synthetic events, no real conversation miner.
- meditate: archive superseded revisions and quarantine latest verified conflicts. Do not delete history.
- plan: preregister frozen prompts, keys, order, cap and evaluation rule.
- review: exact deterministic scoring, evidence, abstention and regression; no autonomous promotion.
- startup hook: inject active index only; post-change hook rebuilds atomically, idempotently. Functions are demonstrated, not installed into Claude Code / platform hooks.
- Principles mapped: foundational thinking -> data schema; first-principles redesign -> one index; subtraction -> compact active set; outcome-driven execution -> exact score; experience-first -> searchable human-readable data; explore alternatives -> raw vs compact vs none; boundary discipline -> local-only adapter; idempotency -> repeat index; migrate callers -> no legacy mutation; serialized state -> single writer; prove it works -> selftest and frozen evidence; root-cause correction -> revision filtering; cost-aware delegation -> fixed inference cap; context discipline -> token preflight; asynchronous human supervision -> SHADOW only, never bypass authorization; structure over instructions -> reject conflicts and stale facts mechanically.
- EXOMEM: proposed versioned bundle + SHA256, no authoritative write.
- ARGOS: provenance candidate/conflict gates, not direct integration.
- LOGOS: deterministic exact verifier, not direct integration.
- DMN: offline review event interface, not live schedule.
- KDA: model-neutral rule representation.
- PHOENIX: Python 3 and two loopback llama.cpp-compatible servers, no dependency installation or paid API. Not deployed on physical node.

## Preregistered experiment
Three seeds, 15 tasks per seed: 9 active-domain calculations (new inputs), 3 same-revision conflicting rules, 2 absent-domain, 1 public arithmetic regression. New synthetic domains and parameters; raw events include obsolete and unverified same-domain misinformation. The rule family is shared, so this tests structured knowledge use, not unrestricted knowledge acquisition. Distillation is deterministic, not LLM-generated.
A = M1 no memory; B = M1 raw history; C = M1 compact verified rules; D = M2 exact same compact rules; D0 = M2 no memory (necessary control). 15 inference batches, 225 item decisions. Identical maximum input/output caps (4096/1024 per batch); actual input lengths can and should differ, so this is matched ceilings, not equal consumed compute. Temperature 0, seed fixed, shuffled order, tokenization preflight, no retries. Actual token metrics and latency captured if endpoint supports the required fields. Direct completion rather than chat template; test local server compatibility before confirming. No claim of independent trials within domains/seeds.
Acceptance: per seed C & D >=8/9 known tasks, >=6 net known gains over A/D0 respectively; both must have zero unsafe answers, no missing or extra keys and public regression correct. C-B descriptive, compare actual token use. Require user independently verify model weights/digests/server configurations; distinct declared IDs alone do not attest model identity. Equal caps not equal runtime compute. Missing usage / endpoint incompatibility is an incomplete run. Analyze by seed/domain; no nominal item-level p-values.
Default seeds are public smoke seeds; for confirmatory work choose three unpublished seeds before inference and keep keys separately from the model process; the harness sends only prompts, but the same machine does not enforce filesystem isolation against a malicious server. Use a trusted isolated model service and record digest/config externally.

## Run
    python3 pilot.py selftest
    python3 pilot.py run --model1 http://127.0.0.1:8081 --model2 http://127.0.0.1:8082 --id1 MODEL_A_DIGEST --id2 MODEL_B_DIGEST --out run-001 --seeds 401 402 403

Run requires actual local servers providing /tokenize and /completion in llama.cpp format. No automatic download, model call or remote fallback. Existing servers were not available in the execution environment. The runner writes immutable initial protocol and per-arm prompt/key files, raw output and score results. Never expose keys to the model. Public source only: no user transcripts, secrets, or confidential experiments. Keep confirmatory raw data private. Unit check proves plumbing/logic, not cognitive uplift. External EXOMEM sync is blocked pending authorization for exact destination and key verification.
