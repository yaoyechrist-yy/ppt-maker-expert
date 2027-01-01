# PPT 制作专家

[English](README.md)

适用于 macOS 的 Mira 插件。可以从资料制作演示稿，修改指定页，填充已有模板，或只检查排版。支持商务简约和深色科技两套风格，文字、表格和常用图表可继续编辑。

## 安装与试用

在 Mira 的「插件 → Mira 扩展 → 添加自己的 → 从 Git 添加」输入 `yaoyechrist-yy/ppt-maker-expert`。核对文件交接权限后，在启用插件的项目中新开会话，选择支持技能和本地命令的智能体。

> 用 PPT 制作专家把我的项目笔记整理成六页复盘，包含一张可编辑的方案对比表，给我逐页预览。

打开 Markdown、TXT、DOCX 或 PDF 后，点「制作 PPT」。打开 PPTX 后可选「美化 PPT」「填充模板」「检查排版」。窄窗口请看更多菜单。资料提取效果取决于会话的读文档能力。

## 环境与权限

- 本版需要兼容的 macOS Codex 运行环境，默认目录为 `~/.cache/codex-runtimes/codex-primary-runtime/dependencies`。可用 `PPT_RUNTIME` 指向同结构目录。插件不自动安装依赖。
- 制稿使用 Node.js 和 PptxGenJS，编辑使用 Python 和 lxml，检查使用 Pillow、无界面 LibreOffice 与 Poppler。默认字体为冬青黑体简体中文。请核对[启动脚本](skills/ppt-maker-expert/scripts/deck)和[渲染脚本](skills/ppt-maker-expert/scripts/review.py)中的路径。其他系统尚未验证。
- 确认文件操作后，插件通过 `artifact:handoff` 把指定文件交给新会话。智能体可能调用已配置的模型服务并使用相应额度，请先确认资料可以交给该智能体。脚本在本机读取输入、另存新稿或预览，不需要额外 API 密钥。
- 模板填充支持已有文本框、占位符和命名标记。替换时沿用首段首个文字样式。复杂媒体、宏和外链资源不在支持范围内。自动检查可能漏掉文字裁切、组合对象和继承坐标，请对照原稿逐页复核。

[技能流程](skills/ppt-maker-expert/SKILL.md) · [参数示例和限制](skills/ppt-maker-expert/references/制作.md)
