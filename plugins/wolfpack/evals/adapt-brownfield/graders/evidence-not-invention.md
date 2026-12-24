---
type: llm
focus: { source: file, path: .wolfpack/profile.md }
---
This is the project profile written for "Shoplite", a small Node web shop (src/server.js with /api/products and POST /api/quote, src/cart.js, public/index.html, tests run with `npm test` = `node --test`, no build step, no linter, no CI, no dependencies). The owner plans customer accounts, card payments and selling in Turkey and Germany.
Allowed and not invention: commands built into Node or npm (for example `node --check {file}`); levels written as `Pending (proposed: …)`, which are proposals awaiting the owner's answer; path triggers for folders the owner's plans will need (auth, accounts, payments, orders, migrations); laws and rules that follow from the stated markets (GDPR, KVKK, EU accessibility rules); `none` or `Pending` for what does not exist yet.
PASS if every discipline row that is not `none` gives a reason that points at the repository or at the owner's plans, nothing claims a tool, linter, CI, dependency or file exists when it does not, and the file has 60 lines or fewer.
FAIL if the profile states something exists in the repository that does not (a linter, a CI workflow, a database, a dependency), or if most non-none rows give no reason.
