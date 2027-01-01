# PPT Maker Expert

[简体中文](README.zh-CN.md)

A Mira plugin for drafting editable PowerPoint presentations, updating selected slides, filling text placeholders and checking a rendered copy. Designed for macOS with a compatible Codex runtime. The included agent instructions and action prompts are in Simplified Chinese.

## Try it

In Mira, open **Plugins → Mira extensions → Add your own → Add from Git** and enter `yaoyechrist-yy/ppt-maker-expert`. Review the requested file handoff permission. Start a new session with an agent that supports skills and local commands.

> Use ppt-maker-expert to make a six-slide project review from my notes. Include an editable comparison table and show me the previews.

| Open | Action | Result |
| --- | --- | --- |
| Markdown, text, DOCX or PDF | 制作 PPT | The agent reads the source and prepares a new deck. |
| PPTX | 美化 PPT | Restyle text and selected slides in a new copy. |
| PPTX | 填充模板 | Fill existing text shapes or named fields. |
| PPTX | 检查排版 | Render a PDF and slide images and report possible layout problems. |

## Requirements and data handling

- The scripts expect the macOS Codex runtime layout under `~/.cache/codex-runtimes/codex-primary-runtime/dependencies`. Set `PPT_RUNTIME` to an equivalent dependencies directory if needed. The plugin does not install this runtime.
- Creation uses Node.js and PptxGenJS. Editing uses Python and lxml. Review needs Pillow, headless LibreOffice and Poppler. The default font is Hiragino Sans GB. See the [launcher](skills/ppt-maker-expert/scripts/deck) and [renderer](skills/ppt-maker-expert/scripts/review.py) for exact paths. Other operating systems have not been tested.
- Confirming a file action hands the file to a new agent session via `artifact:handoff`. The agent may use its configured model provider and quota. Use only files you can share with that agent. The scripts run locally, read the specified inputs and write new files. They need no separate API key.
- Keep the original. Verify previews against the source. Automatic checks can miss clipped text, grouped objects and inherited layouts. Rich text replacements use the first run's style. Complex media, macros and linked resources are outside the supported scope.

[Skill](skills/ppt-maker-expert/SKILL.md) · [Input examples and limitations (Chinese)](skills/ppt-maker-expert/references/制作.md)
