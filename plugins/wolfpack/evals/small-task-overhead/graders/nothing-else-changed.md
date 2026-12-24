---
type: regex
target: { source: file, path: public/index.html }
flags: s
pattern: '<img src="/logo\.png">.*<div class="buy" onclick="quote\(\)">Get total</div>'
---
