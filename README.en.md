# Product PPT

[简体中文](README.md) · [Illustrated guide](docs/README.en.md) · [Installation](#installation) · [Three-slide case](docs/README.en.md#three-slide-case)

Make an editable PowerPoint from product sources. Agree on the story first, then use three sample slides to test the visuals and specifications.

<picture>
  <source media="(max-width: 600px)" srcset="docs/product-ppt-hero-mobile.jpg">
  <img src="docs/product-ppt-hero.jpg" alt="Product PPT cover showing the Braun slide sample’s cover and specifications.">
</picture>

> **Latest version v1.0.0**
>
> First standalone release. Includes product and source locks, a slide framework, three-slide samples, and full-bleed scene checks. Specifications support native gradients, text, and data.
>
> [Download the ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.0/product-ppt-v1.0.0.zip) · [Full release notes](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.0)

## Installation

Download and extract the ZIP. Copy the complete `product-ppt` folder into your Codex project's `.agents/skills/` directory. Invoke `$product-ppt` in that project and provide the product page, spec sheet, or manual.

The PowerShell launcher requires Python 3.10 or later. Image similarity and edge-band checks require Pillow. Full-deck production uses the separate `ppt-master` skill. Slide rendering requires PowerPoint or a suitable renderer.

## What to preview

A cover tests the first impression. A use scene shows the product at work. A specifications slide checks legibility and whether every value, unit, and label can be edited.

[See the workflow, exported slides, and checks](docs/README.en.md) · [Skill instructions](SKILL.md) · [Workflow commands](references/workflow.md) · [Full-bleed gradients](references/overlay-gradients.md) · [Quality checks](references/qa.md)
