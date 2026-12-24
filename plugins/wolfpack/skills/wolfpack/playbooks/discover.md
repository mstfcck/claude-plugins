# Discover: from an idea to a sealed brief

Goal: decide with the user whether to build, what to build first, and on which platform. The output is `.wolfpack/brief.md`, the first decisions, and a Go / No-go verdict. No product code yet: in discovery mode the hooks block writes outside `.wolfpack/` and `prototypes/`.

## 1. Start

- If there is no `.wolfpack/`, run `wp init`. In an empty folder it starts in discovery mode.
- Restate the idea in one sentence, in the user's words. Name the assumption that would sink it if it were wrong.

## 2. Ask what only the user knows

Ask at most 3–4 questions at a time, highest leverage first. Give each question options and a recommended default, so the user can answer in one click (`AskUserQuestion`; otherwise a short numbered list). Do not ask what you can find out or sensibly default.

The questions that shape everything else:

- **Users and problem:** who has the problem, how they solve it today, and what is painful about that.
- **Platforms:** where people will use it (phone, web, desktop, TV, watch), and whether it must work offline.
- **Markets and languages:** which countries. This decides the privacy laws (GDPR, KVKK, CCPA, …) and the languages.
- **Data:** what personal data it touches (accounts, location, children's data, payments, health).
- **Scope and money:** the smallest version that would be useful; budget for paid services; how it might make money, if it should.
- **Constraints:** deadline, who maintains it, skills and tools already in place.

## 3. Challenge the idea, honestly

- Check whether existing products already solve it well. If they do, say so and ask what would be different.
- Look for the simplest version that tests the riskiest assumption: a shared document, a spreadsheet, a clickable prototype, a no-code tool. Recommend it when it would do.
- Research only where a decision needs facts: store rules, a law, a platform limit, a price. Write a scout task (`wp research <topic> --question "…"`) and give it to `wolfpack:scout`; every fact carries its URL and the date.
- A prototype to test the idea with the user is a design step: `wp slice new --title "Prototype: …" --criterion "…" --touches ui --start`, then `wp next`; the builder makes it in `prototypes/`.

## 4. Write the brief as you go

Fill `.wolfpack/brief.md` section by section with what the user said and what research showed. Keep sections short. Write `Pending` for anything not known yet. Never invent users, numbers or markets.

## 5. Platform and stack

This is Foundational. Present 2–3 options in a small table, in user terms:

| Option | What it means for the product | Cost and time | What you give up |
|---|---|---|---|

Cover reach (which devices and stores), time to a first version, running cost, who can maintain it, and lock-in. Recommend one and say why. Check current versions and platform rules (Context7, web search) before recommending. Record the choice with `wp decide --class foundational … --user-words "…"`.

## 6. Cut the MVP

- List the must-haves for the first useful version, and the anti-goals (what it will not do yet).
- Give a verdict with reasons: **Go**, **Go with changes**, **Needs research** (name the open question and how to answer it), or **No-go**.
- Name one success measure the user can check after launch.

## 7. Challenge, then seal

When Problem, Users, Platforms and MVP scope are filled, run `wp next`: it writes a task for `wolfpack:challenger`, an independent check that never saw this conversation. Start it with the model and prompt `wp next` prints.

- Tell the user the verdict (GO, GO-WITH-CHANGES, NEEDS-RESEARCH or NO-GO) and each risk with its source, in plain words. Write the risks the user accepts in the brief's `## Feasibility and risks`.
- GO-WITH-CHANGES: walk the user through each change; they accept or reject each. A change to the brief's content needs a new verdict (`wp next`).
- NO-GO or NEEDS-RESEARCH: present the challenger's smaller alternative or the open question. Sealing anyway is the user's call, in their words: `wp seal --override "<their words>"` records it as a Foundational decision.

Sealing is Foundational: ask for permission. After it, the brief changes only through a decision. `wp seal` refuses without the challenger's verdict on the brief as it is now, and switches the project to build mode.

Then continue with the adapt playbook to set the discipline depths; the first slice of a new product gets an architecture step from `wp next`.
