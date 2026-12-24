---
name: simplified-technical-english
description: Rewrite, author, and audit English technical procedures, maintenance manuals, SOPs, and hardware or software documentation using Simplified Technical English (ASD-STE100) structural and controlled-vocabulary rules. Make sure to use this skill whenever the user asks to simplify engineering prose, convert rough technical notes (in English, Turkish, or other languages) into unambiguous or translation-ready English instructions, reorder WARNING/CAUTION alerts, break 4+ word noun clusters, eliminate passive procedural commands, or audit technical docs for STE compliance—even if they do not explicitly mention "ASD-STE100." Do not use for translating into non-English target languages, marketing/social copy, creative writing, operative legal contracts, or code generation.
license: MIT
compatibility: Python 3.11+ (standard library only) for deterministic verification via scripts/ste_verifier.py
metadata:
  version: "0.1.1"
  specification: "ASD-STE100 (Aligned)"
---

# Simplified Technical English (ASD-STE100)

Convert complex, ambiguous, or rough engineering prose into low-ambiguity English technical documentation aligned with ASD-STE100, or audit existing repository manuals for structural, safety-ordering, and controlled-lexicon compliance.

## Scope & Near-Miss Boundary

- **In Scope:** Rewriting or authoring English maintenance manuals, SOPs, installation guides, troubleshooting steps, hardware/software operational procedures, or auditing English technical drafts (including converting rough non-English engineering notes into controlled *English* procedures).
- **Out of Scope (Bypass STE Workflow):**
  - **Non-English target prose** (for example, translating an English manual *into* Turkish): ASD-STE100 governs English syntax and vocabulary only. Translate naturally with accurate domain terminology.
  - **Marketing, social media, persuasive, or creative copy**: respond in natural prose without STE word-count tables.
  - **Operative legal contracts, patents, or statutory clauses**: decline controlled-lexicon rewriting because replacing defined legal terms can alter legal obligations.
  - **General Q&A or conversational follow-ups**: answer directly without audit templates.

## Epistemic & Specification Note

ASD-STE100 pairs deterministic writing rules with a licensed controlled dictionary maintained by the Simplified Technical English Maintenance Group (STEMG). Enforce every structural rule strictly, apply the bundled controlled-lexicon reference, and declare domain terms explicitly as **Technical Names (`TN`)** or **Technical Verbs (`TV`)**. Unless the user supplies an approved company glossary, label outputs `ASD-STE100-Aligned` rather than formally certified. Reply to surrounding commentary in the user's conversation language while keeping the target STE technical text in English.

## Workflow

### Step 1: Classify Mode and Segment Types

1. Select **Rewrite**, **Audit**, or **Author** from the user's request (`$ARGUMENTS` or conversation context).
2. Separate **Procedural** segments (actions performed by a technician or user) from **Descriptive** segments (system overview, architecture, or theory of operation), because sentence length limits and verb mood rules differ.

### Step 2: Anchor Technical Truth & Declare `TN` / `TV`

1. Extract every measurement, tolerance, unit, part identifier, switch state, and conditional interlock (`if`, `when`) before rewriting so technical values stay intact verbatim. Insert `[SPECIFY VALUE]` if rough notes omit a critical torque, voltage, pressure, or duration—never invent numbers.
2. Declare domain-specific component or system nouns as **Technical Names (`TN`)** (for example, `circuit breaker CB-12`, `thermal-sensor harness`, `cooling fan`) and specialized trade processes as **Technical Verbs (`TV`)** (for example, `calibrate`, `torque`, `solder`, `compile`).

### Step 3: Apply ASD-STE100 Structural & Lexical Rules

Consult `${CLAUDE_SKILL_DIR}/references/ste-lexicon-and-rules.md` whenever resolving part-of-speech locks or complex rewrites, and enforce these core constraints:

- **Sentence Length:** Keep procedural sentences at **20 words or fewer** and descriptive sentences at **25 words or fewer**.
- **Single Command Rule:** Issue one instruction per procedural sentence unless two actions happen simultaneously (*Hold the insulated probe clip and do a test on the bus voltage*).
- **Paragraph Density:** Limit descriptive paragraphs to **6 sentences maximum** (one topic per paragraph); format sequential procedures as numbered vertical lists.
- **Noun Clusters:** Keep consecutive nouns to **3 words or fewer**; clarify 4+ word clusters using prepositions or hyphens (*connector of the thermal-sensor harness*).
- **Voice, Mood & Articles:** Write procedures in the **imperative mood** (*Open valve V-1*, never passive *Valve V-1 is opened* or modal *You should open*). Use **active voice** in descriptions and include articles (*a*, *an*, *the*).
- **Simple Tenses & `-ing` Rule:** Avoid progressive verb forms (*is monitoring* -> *checks*) and unapproved `-ing` gerunds/participles outside declared Technical Names (*An electric arc*, not *Arcing*).
- **Controlled Lexicon & POS Locks:** Replace unapproved forms (`utilize` -> `use`, `prior to` -> `before`, `in order to` -> `to`, `sufficient` -> `enough`, `ensure` -> `make sure`, `follow precautions` -> `obey precautions`, `close to` -> `near`, `about 5` -> `approximately 5`, `test` as verb -> `do a test on` / `check`).
- **Pre-Step Safety Alerts:** Place `WARNING` (personal injury/death) and `CAUTION` (equipment/data damage) immediately **before** the step they govern. Keep `NOTE` strictly informational with zero hazards or commands.

### Step 4: Deterministic Verification & Severity Logging

1. Run the bundled zero-dependency verifier on your draft or target file before finalizing:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/ste_verifier.py" <target_file.md> --mode procedural --tn "term 1,term 2"
   ```
   Or pipe the STE technical text block directly via `--stdin`:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/scripts/ste_verifier.py" --stdin --mode descriptive --tn "term 1,term 2" <<'EOF'
   [STE text here]
   EOF
   ```

2. Resolve any reported `MAJOR` issues (post-step safety alerts, hazards inside `NOTE`, passive procedural steps) and `MINOR` issues (sentence/paragraph length, 4+ noun clusters, unapproved lexicon, unmasked `-ing` tokens) until the verifier passes cleanly.
3. If a source sentence is genuinely ambiguous, preserve safety by adding a `Rollback / Verification Note` quoting the original text with `[VERIFY MEANING]`.
4. Format the deliverable using `${CLAUDE_SKILL_DIR}/references/output-templates.md`. For large multi-file repository scans, delegate read-only inspection to the `ste-auditor` subagent when helpful.

## Bundled Resources

- `${CLAUDE_SKILL_DIR}/scripts/ste_verifier.py` — Deterministic Python 3 CLI checker for sentence/paragraph limits, noun clusters, passive procedural voice, safety alert ordering, and controlled vocabulary.
- `${CLAUDE_SKILL_DIR}/references/ste-lexicon-and-rules.md` — Full structural table, controlled-lexicon POS replacements, and worked procedural/descriptive examples.
- `${CLAUDE_SKILL_DIR}/references/output-templates.md` — Structured Markdown output templates for `Rewrite`, `Author`, and `Audit` workflows.
