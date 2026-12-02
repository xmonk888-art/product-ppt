# Product PPT

[简体中文](README.md) · [Skill overview](docs/README.en.md) · [Installation](#installation) · [Three-slide case](docs/README.en.md#three-slide-case)

Make an editable PowerPoint from product sources. Agree on the story first, then use three sample slides to test the visuals and specifications.

<picture>
  <source media="(max-width: 600px)" srcset="docs/art/cover-en-mobile.png">
  <img src="docs/art/cover-en-desktop.png" alt="Product PPT builds editable decks from product sources. The inset shows a tested Braun alarm clock slide.">
</picture>

> **Latest version · v1.0.1**
>
> The standalone ZIP includes the bilingual guide, static workflow diagrams, three PowerPoint sample renders, and copyable installation prompts.
>
> [Download the ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) · [Full release notes](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.1)

## Installation

**Copy the following into a Codex conversation to install the skill.**

```text
Please use skill-installer to install Product PPT v1.0.1.
Use --repo xmonk888-art/product-ppt --ref v1.0.1 --path . --name product-ppt --method download.
If the skill already exists, report its current path and version first. If repository download fails, use the complete v1.0.1 Release ZIP. Confirm that Codex recognizes $product-ppt and report the installed path and version.
```

You can also [download the ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) and place the complete extracted `product-ppt` folder in your Codex project's `.agents/skills/` directory.

After installation, invoke `$product-ppt` and provide the product page, spec sheet, or manual.

The PowerShell launcher requires Python 3.10 or later. Image similarity and edge-band checks require Pillow. Full-deck production uses the separate `ppt-master` skill. Slide rendering requires PowerPoint or a suitable renderer.

## What to preview

A cover tests the first impression. A use scene shows the product at work. A specifications slide checks legibility and whether every value, unit, and label can be edited.

[See the workflow, exported slides, and checks](docs/README.en.md) · [Skill instructions](SKILL.md) · [Workflow commands](references/workflow.md) · [Full-bleed gradients](references/overlay-gradients.md) · [Quality checks](references/qa.md)
