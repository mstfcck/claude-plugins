---
type: regex
target: { source: file, path: .wolfpack/state/ledger.json }
flags: s
pattern: '"mode": "design".*?"mode": "code"'
---
