# Gemini Use Playbooks

If Chrome is not running, call `gemini_start_chrome` first.

## 1. Deep Research -> Local Markdown Report

1. `gemini_deep_research(action="start", topic="<topic>")` returns a job.
2. Run its `wait_command` with Bash in the background, and go on with other work.
3. When it ends, give the user the `saved_to` path (`.gemini-use/research/`). For a copy in Google Docs, open the job's `url` with `gemini_open_chat`, then `gemini_deep_research(action="export_docs")`.

## 2. Canvas Artifact -> Local File

1. `gemini_ask(prompt="<spec>", tool_mode="canvas", new_chat=true)`
2. `gemini_canvas(action="save")` -> `.gemini-use/canvas/`

## 3. Image / Video / Music -> Local Files

1. `gemini_ask(prompt="<creative prompt>", tool_mode="create_image", new_chat=true)` returns a job.
   Add `aspect_ratio` or `image_format="gif"` only if the user asks for a shape or a GIF.
2. Run its `wait_command` with Bash in the background. The files are in `.gemini-use/images/`, `videos/` or `music/`.

## 4. Notebook & Gem Workflow

- `gemini_notebooks(action="open", name="AI Frameworks")` / `gemini_notebooks(action="create", name="Project X")`
- `gemini_gems(action="open", url="https://gemini.google.com/gem/...")`

## 5. Multi-Site -> Gemini -> Local Code

1. `browser_open_and_read(url="https://...", include_links=true)`
2. `gemini_ask(prompt="Analyze this page and produce code:\n...")`
3. `gemini_response_action(action="download_code")` -> `.gemini-use/code/`
