---
description: Generate an image, video, or music track in Gemini Web and download it locally
argument-hint: <image|video|music> <prompt>
---

Select `create_image`, `create_video`, or `create_music` from `$ARGUMENTS` and send the prompt with `gemini_ask(prompt=..., tool_mode=..., new_chat=true)`. For an image, pass `aspect_ratio` (1:1, 9:16, 3:4, 4:3 or 16:9) or `image_format` (`image` or `gif`) if the user asks for that shape or for a GIF. If the user names a folder, pass it as `output_dir`; else the files go to `.gemini-use/images/`, `videos/` or `music/` in the project. It runs in the background: run the returned `wait_command` with Bash in the background, tell the user it has started, and go on. Do not poll.

When it ends: reply in one or two sentences with the saved path. Do not read the file, summarize it or repeat its content unless the user asks.
