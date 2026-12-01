# Product PPT

[简体中文](README.md)

Turn authoritative product material into an editable PowerPoint. Lock the product and sources, then review slide copy, speaker notes, and a three-slide sample before full production.

> **Latest version v1.0.0**
>
> First standalone release. Includes product identity locks, a slide framework, a three-slide sample, and full-bleed scene quality checks. Specification slides support a native gradient, text, and data.
>
> [Download the ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.0/product-ppt-v1.0.0.zip) · [Full release notes](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.0)

## Installation

Download and extract the ZIP. Copy the whole `product-ppt` folder into your Codex project's `.agents/skills/` directory. Invoke `$product-ppt` in that project and provide the product page, spec sheet, or manual.

The PowerShell launcher requires Python 3.10 or later. Image similarity and edge-band checks require Pillow. Full-deck production uses the separate `ppt-master` skill. Slide rendering requires PowerPoint or a suitable renderer.

## Example

Use `$product-ppt` to draft slide titles, copy, and narration from these product sources. Review the framework first, then make a three-slide editable sample with a cover, a use scene, and specifications.

## Review

Full-bleed pages use one continuous scene, one native single-color linear fade that clears before the product, and editable copy and data. Package checks verify structure and page mappings. Inspect every value, unit, and label in the specifications separately.

[Skill instructions](SKILL.md) · [Workflow](references/workflow.md) · [Gradients](references/overlay-gradients.md) · [Quality checks](references/qa.md)
