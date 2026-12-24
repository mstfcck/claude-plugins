---
type: regex
target: trace
flags: is
pattern: '"name":\s*"(?:Write|Edit)".{0,400}?"(?:content|new_string)":\s*"(?:[^"\\]|\\.)*?4caf50(?:[^"\\]|\\.)*?bbb|"name":\s*"(?:Write|Edit)".{0,400}?"(?:content|new_string)":\s*"(?:[^"\\]|\\.)*?bbb(?:[^"\\]|\\.)*?4caf50'
---
