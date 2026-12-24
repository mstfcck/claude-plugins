# Design: plan the product's look and flow, then draw it (mode `design`)

Goal: the user sees a professional design of the main flow and chooses its direction before anything is built. A design that skips the plan, or that nobody looked at, reads as a mockup.

**Draw with Claude Design when you have it**, as artboards on one canvas: it is a real design tool, and the user can edit it. Hosts name its tools differently; use the first you have:

- The `claude-artifacts` tools (Claude Desktop): `guide` with intent `design`, then `create_from_type` with the slug it names, then `publish_files` with your artboards. Read the type's instructions in full before drawing; they set the canvas format.
- The Artifact tool: `quickstart` with intent `design`, then publish with the Design `type_url` it returns, a title and `auto_open: "after_first_write"`, then follow the instructions that result carries.
- The `design` skill (`/design`), with the plan as its brief.

Each publish may ask the user for permission: publish the artboards together, not one by one. Put the canvas link in `index.md` and `spec.md`. Then read the canvas's `project/` files (`read_file`, or the Artifact tool's read) and copy them into `prototypes/<slice>/canvas/`: the code step and the design review cannot open the canvas. HTML written by hand is the fallback without a design tool; say in the report which one you used.

## 1. Plan before drawing

Write `prototypes/<slice>/plan.md` (or the first page of the design) and keep it short:

- **Users and use:** from the brief: who, on which device, where, how often, the job they come to do, and the feeling the product should give.
- **References:** 3–5 products these users already know in this category: what to take, what to avoid. A fact you are not sure of goes into Questions (the lead can send a scout).
- **Platform:** the target platforms' current guidelines (Apple HIG, Material 3, the web): navigation pattern, controls, type sizes. Look them up; never quote them from memory. A page that does not load (many guideline sites need a browser): use `.wolfpack/research/` or the profile's platform row, else mark the values as assumed and put them in Questions so the lead sends a scout.
- **Screens and structure:** every screen of the MVP with its content and main action, and how a person moves between them.
- **Key flows:** the 2–3 journeys that matter most, step by step.
- **Principles:** 3 short rules that decide trade-offs (for example "one main action per screen").
- **Content:** real or realistic text, names, numbers and images for this product. No lorem ipsum.

## 2. Concepts

- Make 2–3 clearly different directions of the key screen, not variations of one. Show each one filled and empty (the first run is the first impression).
- After the user picks, design the key flows end to end with the chosen direction.
- One HTML file per concept in `prototypes/<slice>/`, plus `index.md` there with one line per concept: what it is good at, and what it gives up.

## 3. Foundations

Name the tokens each concept uses by role (`color.text.primary`, `space.md`), not by value: colours with contrast pairs, type scale, spacing, radius, elevation, motion.

- Text contrast at least 4.5:1 (3:1 for large text and UI parts). Measure the pairs.
- Touch targets at least 24×24 CSS px (WCAG 2.2); 44–48 on mobile by platform convention; TV needs a visible focus state and a 10-foot type scale.
- Reduced motion and dark mode when the platform has them.
- In an existing product, take the tokens that already exist (theme, CSS variables, style files) before adding any.

## 4. States and access

For the flows, draw the states people meet, each as its own screen or artboard, not only in words: empty, loading, error, success, offline, no permission, long content, first run. Use real controls with accessible names, labels on inputs, a visible focus order.

## 5. Look at it

Look at every concept and state at the target sizes before you report: for a Claude Design canvas with the `artifact-emulator` skill when your skills list it (it shows the canvas as the user sees it; when none is listed, check the artboards' source against sections 3–4 and write "not looked at, checked from source" in the report), or for HTML with a headless browser where one is available (for example a short Playwright script that opens the file and saves a screenshot), then read the image. Fix what looks unfinished: alignment, spacing rhythm, type hierarchy, contrast, crowded or empty areas. A concept nobody looked at is not done.

## 6. Spec

Write `prototypes/<slice>/spec.md` from the design-spec template the task names: one row per concept, then the exact sizes, tokens, states, timing and accessibility the build needs. The code step reads this file, not your HTML, so put every value it needs there. The `artifact:` check fails without it.

## 7. Report

In the report: the plan and the concepts with their paths, the tokens file if you made one, what you checked in the rendered screens, and the acceptance criteria the build should check for each state. A design question that changes scope or cost goes into Questions (status `needs-user`).
