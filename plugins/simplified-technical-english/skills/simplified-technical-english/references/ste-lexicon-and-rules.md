# ASD-STE100 Structural Rules, Controlled Lexicon & Worked Examples

Use this reference when rewriting complex prose, resolving part-of-speech (POS) conflicts, or citing specific rule categories during an audit.

## 1. Structural & Grammatical Rules

| Rule Category | Procedural Text (Tasks & Steps) | Descriptive Text (Architecture & Theory) | Why It Matters |
|---|---|---|---|
| **Sentence Length** | **20 words maximum** | **25 words maximum** | Prevents clause-attachment errors under maintenance pressure and improves machine translation accuracy. |
| **Paragraph Length** | Prefer numbered vertical steps (`1.`, `2.`) | **6 sentences maximum** (one topic per paragraph) | Keeps visual scanning fast on shop-floor tablets and printed job cards. |
| **Single Instruction** | One command per sentence (two allowed only when simultaneous: *Hold clip A and pull plug B.*) | One main idea per sentence | Prevents technicians from skipping a second action buried at the end of a sentence. |
| **Noun Clusters** | **3 consecutive nouns maximum** | **3 consecutive nouns maximum** | Long noun strings (*runway light connection resistance calibration*) hide modifier relationships; break with prepositions or hyphens (*calibration of the resistance on the runway-light connection*). |
| **Voice & Mood** | **Imperative, active** (*Open valve V-2.*) | **Active voice** (*The pump supplies oil.*) | Passive voice (*Valve V-2 is opened*) hides who performs a safety-critical action. |
| **Articles & Determiners** | Include *a*, *an*, *the*, *this*, *these* | Include *a*, *an*, *the*, *this*, *these* | Eliminates noun/verb ambiguity in English (*Turn the shaft* vs. telegraphic *Turn shaft*). |
| **Verb Tenses & `-ing`** | Imperative, infinitive (*to*), simple present/past/future | Simple present, simple past, simple future (*will*) | Progressive tenses (*is monitoring*) and dangling `-ing` clauses create temporal and causal ambiguity. `-ing` words are permitted only inside declared Technical Names (*cooling fan*, *landing gear*, *O-ring*) or non-participle prepositions (*during*). |

## 2. Safety Alert Hierarchy & Placement

1. **`WARNING` (Personal Injury or Death):** Place immediately **before** the step where the hazard exists. State the hazard clearly and how to avoid injury.
2. **`CAUTION` (Equipment, Component, or Data Damage):** Place immediately **before** the step where damage can occur. Never merge lethal injury hazards and minor equipment cautions into a vague `NOTE`.
3. **`NOTE` (Informational Only):** Contains supplemental context only—never commands, prohibitions (*Do not...*), or hazard warnings.

## 3. High-Frequency Controlled Vocabulary & Part-of-Speech Locks

ASD-STE100 enforces a strict **one-word, one-part-of-speech, one-meaning** principle for core vocabulary while allowing domain nouns and specialized operations to be declared as **Technical Names (`TN`)** and **Technical Verbs (`TV`)**.

| Unapproved / Misused Form | Approved STE Replacement | POS Lock / Explanation |
|---|---|---|
| `utilize`, `employ`, `make use of` | `use` (verb) | Eliminate synonyms for the same core action. |
| `commence`, `initiate` | `start` (verb) | Single approved verb for beginning an action or process. |
| `terminate`, `cease`, `finalize` | `stop` or `finish` (verb) | Single clear completion verb. |
| `prior to` / `subsequent to` | `before` / `after` | Simple temporal prepositions. |
| `in order to`, `so as to` | `to` | Remove multi-word infinitive filler. |
| `sufficient`, `adequate` | `enough` | Single approved sufficiency quantifier. |
| `ensure`, `verify` | `make sure` / `check` | Use `make sure` for confirming a required state; `check` for inspection. |
| `follow` (instructions/rules) | `obey` (verb) | In STE, `follow` means *come or move after*, never *obey*. |
| `close to` (proximity) | `near` (preposition) | In STE, `close` is locked as a verb (*Close the access door*). |
| `test` (used as a verb) | `do a test on` or `check` | In STE, `test` is approved only as a noun (*a pressure test*). |
| `oil` / `grease` (used as verbs) | `lubricate ... with oil/grease` | Keep substance words locked as nouns unless declared as a `TV`. |
| `about` (before measurements) | `approximately` | Avoids confusion between spatial *about* and numeric tolerance. |
| `may`, `might`, `should` | `can`, `must`, or imperative | Eliminates modal ambiguity between permission, obligation, and hazard possibility. |
| `assist`, `facilitate` | `help` (verb) | Plain core verb. |
| `attempt`, `endeavor` | `try` (verb) | Plain core verb. |
| `modify`, `modification` | `change` (verb/noun) | Plain core word. |
| `accomplish` | `do` or `complete` | Plain core verb. |
| `obtain` | `get` (verb) | Plain core verb. |

## 4. Worked Examples

### Procedural Rewrite (Safety Reordering + Noun Cluster Repair)

**Legacy Input:**
> *"Follow all safety precautions. The hydraulic accumulator pressure relief valve assembly bleed screw should be opened prior to disconnecting the supply hose while monitoring gauge G-2 until about 0 psi is verified. Utilizing uncalibrated gauges may cause damage. WARNING: Pressurized oil at 3,000 psi can penetrate skin."*

**ASD-STE100-Aligned Output (`TN`: `pressure-relief valve`, `hydraulic accumulator`, `bleed screw`, `supply hose`, `gauge G-2`):**

```text
WARNING: Pressurized oil at 3,000 psi can penetrate the skin and cause serious injury.
CAUTION: Use only a calibrated gauge. An uncalibrated gauge can cause damage to the system.

1. Obey all safety precautions.
2. Slowly open the bleed screw on the pressure-relief valve of the hydraulic accumulator.
3. Look at gauge G-2 until the pressure drops to approximately 0 psi.
4. Make sure that the pressure stays at 0 psi before you disconnect the supply hose.
```

### Descriptive Rewrite (Paragraph Discipline + Active Simple Present)

**Legacy Input:**
> *"The thermal management controller module is continuously monitoring exhaust manifold sensor readings in order to initiate cooling fan operation close to 85 C."*

**ASD-STE100-Aligned Output (`TN`: `thermal-management controller`, `exhaust-manifold sensor`, `cooling fan`):**

```text
The thermal-management controller continuously checks the readings from the exhaust-manifold sensor. When the temperature comes near 85 C, the controller starts the cooling fan.
```
