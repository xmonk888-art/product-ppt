# Product PPT

[English](README.en.md) · [技能介绍](docs/README.md) · [安装](#安装) · [三页样稿](docs/README.md#三页实测)

从产品资料出发，制作可审阅、可编辑的 PowerPoint。先确认每页讲什么，再用三页样稿验证视觉和规格版式。

<picture>
  <source media="(max-width: 600px)" srcset="docs/art/cover-zh-mobile.png">
  <img src="docs/art/cover-zh-desktop.png" alt="Product PPT，用产品资料制作可编辑的演示文稿，配图为 Braun 闹钟实测样稿">
</picture>

> **最新版 · v1.0.1**
>
> 双语介绍、静态流程图、三页实测样稿和可复制安装话术已随同一版 ZIP 交付。
>
> [下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) · [完整发布说明](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.1)

## 安装

**复制下面这段到 Codex 对话，即可发起安装。**

```text
请用 skill-installer 安装 Product PPT v1.0.1。
安装参数为 --repo xmonk888-art/product-ppt --ref v1.0.1 --path . --name product-ppt --method download。
如果已有同名技能，请先报告现有路径和版本。仓库下载失败时，请改用 v1.0.1 Release 的完整 ZIP。安装后请确认 Codex 能识别 $product-ppt，并报告路径和版本。
```

也可[下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip)，将解压后的完整 `product-ppt` 文件夹放入当前 Codex 项目的 `.agents/skills/`。

安装后调用 `$product-ppt`，并提供商品页、规格表或说明书。

PowerShell 入口支持 Python 3.10 或更新版本。图片相似度和边带检查需要 Pillow。整套制作使用独立的 `ppt-master` 技能。实际导图需要 PowerPoint 或合适的渲染器。

## 先做哪三页

封面确认第一眼看到的产品。使用页确认图中看得出实际用途。规格页确认数值、单位和标签读得清、可以单独编辑。

[看工作流程、实际导图与验收方法](docs/README.md) · [技能入口](SKILL.md) · [工作流命令](references/workflow.md) · [全幅渐变](references/overlay-gradients.md) · [验收规则](references/qa.md)
