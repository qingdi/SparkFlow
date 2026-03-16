# Cursor Skills

本目录下的 skills 来自 [Anthropic/skills](https://github.com/anthropics/skills)，已安装到项目中供 Cursor Agent 使用。

## 已安装的 Skills

- **algorithmic-art** - 算法艺术
- **brand-guidelines** - 品牌指南
- **canvas-design** - 画布设计
- **claude-api** - Claude API 使用
- **doc-coauthoring** - 文档协作
- **docx** - Word 文档
- **frontend-design** - 前端设计
- **internal-comms** - 内部沟通
- **mcp-builder** - MCP 服务构建
- **pdf** - PDF 处理
- **pptx** - PowerPoint
- **skill-creator** - 创建自定义 Skill
- **slack-gif-creator** - Slack GIF
- **theme-factory** - 主题工厂
- **web-artifacts-builder** - Web 产物构建
- **webapp-testing** - Web 应用测试（Playwright）
- **xlsx** - Excel 表格

## 更新 Skills

需要更新时，可重新克隆并复制：

```bash
git clone --depth 1 https://github.com/anthropics/skills.git .cursor/skills-anthropics
cp -R .cursor/skills-anthropics/skills/* .cursor/skills/
rm -rf .cursor/skills-anthropics
```
