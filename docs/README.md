# Product PPT · 产品演示文稿制作技能

[仓库首页](../README.md) · [English](README.en.md) · [安装](#安装与试用) · [工作流程](#工作流程) · [三页实测](#三页实测)

适合产品介绍、发布会、客户提案与既有产品 PPT 修订。用一个流程管理产品型号、事实依据、审批记录和可编辑交付文件。

<picture>
  <source media="(max-width: 600px)" srcset="art/cover-zh-mobile.png">
  <img src="art/cover-zh-desktop.png" alt="Product PPT，用产品资料制作可编辑的演示文稿，配图为 Braun 闹钟实测样稿">
</picture>

> **最新版 · v1.0.1**
>
> 双语介绍、静态流程图、三页实测样稿和可复制安装话术已随同一版 ZIP 交付。
>
> [下载新版](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) · [完整发布说明](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.1)

## 安装与试用

**复制下面这段到 Codex 对话，即可发起安装。**

```text
请用 skill-installer 安装 Product PPT v1.0.1。
安装参数为 --repo xmonk888-art/product-ppt --ref v1.0.1 --path . --name product-ppt --method download。
如果已有同名技能，请先报告现有路径和版本。仓库下载失败时，请改用 v1.0.1 Release 的完整 ZIP。安装后请确认 Codex 能识别 $product-ppt，并报告路径和版本。
```

也可[下载 ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip)，将解压后的完整 `product-ppt` 文件夹放入当前 Codex 项目的 `.agents/skills/`。

### 安装后试用

准备商品页、规格表、说明书和可用的产品素材，将下面的试用示例复制到 Codex 对话。

```text
用 $product-ppt 做一套可编辑的产品介绍。
先核对型号和来源，给出逐页标题、支撑文案、口播和配图计划。
框架确认后，先做封面、使用场景、规格页三页样稿。
规格数值、单位和标签要能分别编辑，交实际 PPTX 和逐页导图。
```

## 工作流程

框架确认后制作三页样稿。样稿通过后才进入整套 PPTX 制作。

<picture>
  <source media="(max-width: 600px)" srcset="art/workflow-zh-mobile.png">
  <img src="art/workflow-zh-desktop.png" alt="核对资料与型号，确认逐页框架，评审三页样稿，最后交付可编辑 PPTX 与逐页导图。">
</picture>

| 阶段 | 审阅内容 |
| --- | --- |
| 框架 | 型号及版本、事实来源、每页实际标题、文案、口播与配图理由 |
| 三页样稿 | 封面首读、产品和使用环境的关系、规格可读性及可编辑性 |
| 正式交付 | 可编辑 PPTX、从实际文件导出的逐页预览，以及能追溯到该文件的验收记录 |

## 三页实测

**Braun BC02XB 黑色旅行闹钟。样稿来自 v1.0.0 发布前的实测，使用 Windows 上的 PowerPoint 实际导图。** 场景用正面和斜侧两张原厂静物图作外观参考，再生成家中床头、收进行李和旅馆清晨。外壳反光和表盘细刻度可能与实物有细微差异。规格取自原厂资料。 [原厂型号与规格](https://braun-clocks.com/products/bc02x-braun-classic-analogue-travel-alarm-clock-black)

### 封面｜先看到产品

标题留在暖色卧室的左侧，闹钟与床头场景保留在右侧。

[![Braun 闹钟样稿封面，文字在左，床头闹钟在右](preview-cover.jpg)](preview-cover.jpg)

### 使用场景｜用手和行李交代大小

用手持动作说明闹钟怎么收进行李，文字补充体积和到达住处后的用法。

[![Braun 闹钟样稿使用页，手持小闹钟准备放入行李箱](preview-use.jpg)](preview-use.jpg)

### 规格｜把数值和单位留在原生对象里

尺寸、电池、机芯及闹铃功能放在右侧，渐变在闹钟前归零。验收时从 PowerPoint 副本修改规格内容，保存后重新打开核对。

[![Braun 闹钟样稿规格页，可编辑尺寸、电池、机芯和功能在右侧](preview-specs.jpg)](preview-specs.jpg)

## 如何验收

- **场景**。全幅页用一张完整的产品使用场景。原生单色线性渐变在产品前退至透明，文字和规格放在上层。
- **可编辑性**。打开实际 PPTX，逐项核对规格值、单位、标签和条件。单个原生标题也可能通过页面级包检查。
- **导图**。检查每页的构图、文字、裁切和渐变。把实际 PPTX 和逐页导图的 SHA-256 写进验收记录。

主要 PowerShell 脚本需要 Python 3.10 或更新版本，图像相似度和边带检查需要 Pillow。整套制作使用独立的 `ppt-master` 技能。 [技能入口](../SKILL.md) · [渐变规则](../references/overlay-gradients.md) · [QA 细则](../references/qa.md)
