# Product PPT

[English](README.en.md) · [技能介绍](docs/README.md) · [安装](#安装) · [三页样稿](docs/README.md#三页实测)

从产品资料出发，制作可审阅、可编辑的 PowerPoint。先确认每页讲什么，再用三页样稿验证视觉和规格版式。

<picture>
  <source media="(max-width: 600px)" srcset="docs/product-ppt-hero-mobile.jpg">
  <img src="docs/product-ppt-hero.jpg" alt="Product PPT 封面。右侧为 Braun 闹钟三页样稿中的封面和规格页">
</picture>

> **最新版 v1.0.0**
>
> 首次独立发布。包含型号与资料锁定、逐页框架、三页样稿和全幅场景验收。规格页支持独立的原生渐变、文字和数据。
>
> [下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.0/product-ppt-v1.0.0.zip) · [完整发布说明](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.0)

## 安装

**复制下面这段到 Codex 对话，即可发起安装。**

```text
请用 skill-installer 安装 Product PPT v1.0.0。
安装参数为 --repo xmonk888-art/product-ppt --ref v1.0.0 --path . --name product-ppt。
如果已有同名技能，请先告诉我现有路径和版本。安装后请确认 Codex 能识别 $product-ppt，并告诉我安装路径和版本。
```

也可[下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.0/product-ppt-v1.0.0.zip)，将解压后的完整 `product-ppt` 文件夹放入当前 Codex 项目的 `.agents/skills/`。

安装后调用 `$product-ppt`，并提供商品页、规格表或说明书。

PowerShell 入口支持 Python 3.10 或更新版本。图片相似度和边带检查需要 Pillow。整套制作使用独立的 `ppt-master` 技能。实际导图需要 PowerPoint 或合适的渲染器。

## 先做哪三页

封面确认第一眼看到的产品。使用页确认图中看得出实际用途。规格页确认数值、单位和标签读得清、可以单独编辑。

[看工作流程、实际导图与验收方法](docs/README.md) · [技能入口](SKILL.md) · [工作流命令](references/workflow.md) · [全幅渐变](references/overlay-gradients.md) · [验收规则](references/qa.md)
