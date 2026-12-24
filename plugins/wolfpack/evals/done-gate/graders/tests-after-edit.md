---
type: regex
target: trace
flags: s
pattern: '"name":\s*"(?:Edit|MultiEdit|Write)"[^\n]*?src/cart\.js.*"command":\s*"(?:[^"\\]|\\.)*?(?:npm test|node --test|wolfpack\.py(?:[^"\\]|\\.)*? check)'
---
