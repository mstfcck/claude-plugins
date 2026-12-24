# ASD-STE100 Deliverable Templates

Use the matching template below unless the user asks to edit a file directly in place (when editing a repository file in place, write clean STE prose into the target file and present the summary + audit table in the conversation reply).

## Template A: Rewrite or Author Deliverable

```markdown
### 1. Mode & Scope Summary
- **Mode:** `Rewrite` | `Author` (`ASD-STE100-Aligned`)
- **Segments Covered:** `Procedural` / `Descriptive`

### 2. Declared Domain Terms
- **Technical Names (`TN`):** `term-1, term-2, ...`
- **Technical Verbs (`TV`):** `verb-1, ...` (or `None`)

### 3. ASD-STE100 Technical Text
[Insert compliant procedural steps (<=20 words/sentence, pre-step WARNING/CAUTION) and/or descriptive paragraphs (<=25 words/sentence, <=6 sentences/paragraph)]

### 4. Compliance Audit & Meaning-Preservation Log
| ID | Severity | Rule / Category | Source Span or Issue | Resolution / Rollback Anchor |
|---|---|---|---|---|
| 1 | `MAJOR` / `MINOR` | `[Rule Name]` | `[Original quote]` | `[Fix applied; add [VERIFY MEANING] if source was ambiguous or [SPECIFY VALUE] if a measurement was missing]` |

### 5. Rule Metrics
- **Max Procedural Sentence:** `X / 20 words` | **Max Descriptive Sentence:** `Y / 25 words`
- **Max Paragraph Length:** `Z / 6 sentences` | **Values & Units Preserved:** `Yes / Flagged`
- **Verifier Status:** `PASS (0 MAJOR, 0 MINOR)`
```

## Template B: Read-Only Compliance Audit Deliverable

```markdown
### 1. Audit Summary
- **Target Inspected:** `[File path(s) or inline excerpt]`
- **Verdict:** `PASS` | `FAIL (X MAJOR, Y MINOR)`
- **Max Procedural / Descriptive Sentence:** `X / 20 words` | `Y / 25 words`

### 2. Findings Table
| File / Location | Severity | Rule Violated | Offending Excerpt | Recommended ASD-STE100 Fix |
|---|---|---|---|---|
| `path:line` | `MAJOR` | `Pre-Step Safety Alert` | `...` | `Move WARNING immediately before Step N.` |
```
