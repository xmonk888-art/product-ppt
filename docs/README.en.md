# Product PPT · Product Presentation Skill

[Repository](../README.en.md) · [简体中文](README.md) · [Install](#install-and-try) · [Workflow](#workflow) · [Three-slide case](#three-slide-case)

For product introductions, launch decks, customer proposals, and revisions. Manage the product version, source evidence, approvals, and editable deliverables through one workflow.

<picture>
  <source media="(max-width: 600px)" srcset="art/cover-en-mobile.png">
  <img src="art/cover-en-desktop.png" alt="Product PPT builds editable decks from product sources. The inset shows a tested Braun alarm clock slide.">
</picture>

> **Latest version · v1.0.1**
>
> The standalone ZIP includes the bilingual guide, static workflow diagrams, three PowerPoint sample renders, and copyable installation prompts.
>
> [Download the update](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) · [Full release notes](https://github.com/xmonk888-art/product-ppt/releases/tag/v1.0.1)

## Install and try

**Copy the following into a Codex conversation to install the skill.**

```text
Please use skill-installer to install Product PPT v1.0.1.
Use --repo xmonk888-art/product-ppt --ref v1.0.1 --path . --name product-ppt --method download.
If the skill already exists, report its current path and version first. If repository download fails, use the complete v1.0.1 Release ZIP. Confirm that Codex recognizes $product-ppt and report the installed path and version.
```

You can also [download the ZIP](https://github.com/xmonk888-art/product-ppt/releases/download/v1.0.1/product-ppt-v1.0.1.zip) and place the complete extracted `product-ppt` folder in your Codex project's `.agents/skills/` directory.

### Try it after installation

Prepare the product page, specifications or manual, and available product images. Copy the example below into a Codex conversation.

```text
Use $product-ppt to make an editable product presentation.
Verify the model and sources, then draft every title, slide copy,
speaker note, and image plan. After framework approval, create
a cover, a use scene and a specifications slide. Keep the values,
units and labels editable. Deliver the PPTX and exports from it.
```

## Workflow

Build the three-slide sample after the framework is approved. Approval of the sample opens full-deck production.

<picture>
  <source media="(max-width: 600px)" srcset="art/workflow-en-mobile.png">
  <img src="art/workflow-en-desktop.png" alt="Verify sources and product identity, approve the slide framework, review three sample slides, then deliver an editable PowerPoint and exported slides.">
</picture>

| Stage | What to review |
| --- | --- |
| Framework | Product configuration, sources, titles, slide copy, narration, and image plan |
| Three-slide sample | First impression, in-context use, legibility, and editable specifications |
| Delivery | Editable PowerPoint, exports from the actual file, and a review linked to that file |

## Three-slide case

**Braun BC02XB black travel alarm clock. These samples were tested for v1.0.0 and exported from Microsoft PowerPoint on Windows.** The home, packing, and hotel scenes were generated using two studio product references. Subtle reflections and dial markings can differ from the physical clock. Specifications come from the manufacturer. [Braun model and specifications](https://braun-clocks.com/products/bc02x-braun-classic-analogue-travel-alarm-clock-black)

### Cover

The title sits on the left of a warm bedside scene, with the clock on the right.

[![Braun sample cover with copy on the left and the clock on the right](preview-cover.jpg)](preview-cover.jpg)

### Use scene

The hand and suitcase establish scale. The copy explains how the clock fits into a travel routine.

[![Braun sample slide showing a small clock being packed in a suitcase](preview-use.jpg)](preview-use.jpg)

### Specifications

Dimensions, power, movement, and alarm functions sit on the right. The fade clears before the clock. The specification objects were edited in a PowerPoint copy, saved, and checked again after reopening.

[![Braun specifications slide with the clock on the left and editable specifications on the right](preview-specs.jpg)](preview-specs.jpg)

## Quality checks

- **Scene.** A full-bleed slide uses one continuous scene with one native single-color linear fade that reaches zero opacity before the product.
- **Editability.** Open the actual PPTX and inspect every spec value, unit, label, and condition. A native title alone can satisfy the page-level package check.
- **Rendering.** Review composition, text, cropping, and fade on every exported slide. Bind the PPTX and render files to the review with SHA-256.

The PowerShell launcher requires Python 3.10 or later. Pillow is required for image similarity and edge-band checks. Full-deck production uses the separate `ppt-master` skill. [Skill instructions](../SKILL.md) · [Gradient rules](../references/overlay-gradients.md) · [QA reference](../references/qa.md)
