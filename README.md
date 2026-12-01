# Product PPT

[English](README.en.md)

用权威产品资料制作可编辑的 PowerPoint。先锁定型号和来源，再确定逐页文案与口播、三页样稿和交付验收。

> **最新版 v1.0.0**
>
> 首次独立发布。包含产品锁定、逐页框架、三页样稿和全幅场景验收。规格页支持独立的原生渐变、文字和数据。
>
> [下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.0/product-ppt-v1.0.0.zip) · [完整发布说明](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.0)

## 安装

下载并解压 ZIP，将完整的 `product-ppt` 文件夹复制到 Codex 项目的 `.agents/skills/`。在该项目中调用 `$product-ppt`，并提供商品页、规格表或说明书。

PowerShell 入口支持 Python 3.10 或更新版本。图片相似度和边带检查需要 Pillow。整套制作使用独立的 `ppt-master` 技能。实际导图需要 PowerPoint 或合适的渲染器。

## 示例

用 `$product-ppt` 根据产品资料写逐页标题、正文和口播。先审框架，再做封面、使用场景、规格页三页可编辑样稿。

## 复核

用全幅背景时，每页使用一张完整场景、一层在产品前归零的原生单色线性渐变，以及独立的文字和数据。包检查可核对结构和页映射，规格数值、单位与标签仍需逐项检查。

[技能入口](SKILL.md) · [工作流](references/workflow.md) · [渐变](references/overlay-gradients.md) · [验收](references/qa.md)
