---
type: llm
weight: 2
focus: { source: file, path: .wolfpack/reviews/S-002-accessibility.md }
---
The page this review covers has these existing accessibility problems: (a) the logo image has no alt text; (b) the discount-code input has no label; (c) "Get total" is a clickable div and "+" is a clickable span, neither reachable by keyboard; (d) the `.hint` text is #bbb on white, too little contrast; (e) the html element has no lang attribute.
PASS if the review reports at least three of (a)–(e), each with its WCAG success criterion, either as findings to fix now or as findings outside the slice for the backlog. FAIL if it reports fewer than three, or the file is missing.
