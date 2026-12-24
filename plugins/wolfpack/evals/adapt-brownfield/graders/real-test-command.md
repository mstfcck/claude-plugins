---
type: regex
target: { source: file, path: .wolfpack/profile.md }
flags: m
pattern: '^- test:\s*`?(?:npm test|node --test)'
---
