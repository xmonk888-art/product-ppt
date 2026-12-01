# Overlay Gradients

## Contents

- Use case
- Full-bleed scene layout
- Required construction
- Visual acceptance
- Lock and QA

## Use case

Apply this rule when an editable text region needs contrast support over a full-bleed product or environment image. Start the fade in the text region and end it before the product-focus zone. Use a lateral fade for a side column, a bottom-to-top fade for a lower information area, or the opposite direction when the content is mirrored.

## Full-bleed scene layout

When the agreed design uses full-bleed product scenes across the deck, set:

```powershell
.\scripts\run.ps1 project set-demand <project> --background-layout full-bleed-scene
```

This locks the background mode to `fused-environment` and the scope to `all-pages`. Mark every framework page `use_scene_background: true` and describe its scene, product-focus zone, and text side. Apply the rule to specifications and other dense pages. Use a recognizable setting with the correct product in the scene and avoid placing the text over the product. Use this layout as the production composition even when a mixed design would have used a white specifications page.

Author one scene from edge to edge, one full-slide native linear fade using a single color and varying opacity, then editable titles, supporting copy, and values on top. The gradient begins at the text side, reaches zero before the product-focus zone, and stays transparent to the opposite edge. Use at least four distinct stop positions. A plain studio backdrop, separate product cutout, photo and flat-color split, color bands baked into a supposedly full-slide raster, or a solid/part-width overlay fails this layout. Adjust framing or extend the actual scene to provide text space.

Render and inspect every preview and final page. The reviewer checks that the scene continues behind the text, the correct product and its use context are visible, the fade has no seam or residual haze on the product, and the actual labels and specifications are editable. Record these findings as described in [QA](qa.md#visual-checks). A coverage percentage, an embedded-image hash, or passing PPTX structure alone does not establish visual acceptance.

## Required construction

- Use one native linear-gradient shape, not a stack of solid translucent shapes.
- Extend the shape to the full slide edge in the fade direction.
- Keep the text-side stop dark enough for contrast without flattening the background.
- Reach `0%` opacity before the product-focus zone, then add a final `0%` opacity stop at the far slide edge.
- Use at least four stops: dark support, mid transition, transparent arrival, and transparent edge hold.
- Keep the product, environment, reflections, and scene lighting unobstructed after the transparent-arrival stop.

Example left-to-right stop plan:

| Offset | Purpose | Opacity guidance |
|---:|---|---:|
| 0% | text-side support | 65-90% |
| 30-40% | smooth transition | 40-70% |
| 65-75% | transparent arrival | 0% |
| 100% | transparent edge hold | 0% |

Tune the intermediate stops to the image. Do not turn the guidance into a fixed template when product placement or text width differs.

## Visual acceptance

Inspect the three-slide preview and final full-deck contact sheet. Reject the page when any of the following is visible:

- rectangular bands, staircase transitions, or sudden opacity changes;
- a vertical or horizontal seam at the overlay boundary;
- lingering haze over the product after the intended fade;
- a dark solid panel that isolates text from the environment without being explicitly approved;
- insufficient text contrast at presentation scale.

Zoom into at least one dark-background page and one bright-background page. Native-gradient XML compliance does not replace rendered visual inspection.

## Lock and QA

For a mixed layout with gradients on selected pages, record the optional rule in `visual-lock.json`. The full-bleed scene preset enforces the stronger rule on every page directly from the demand lock:

```json
{
  "image_treatment": {
    "overlay_gradient": {
      "mode": "single-native-linear-to-transparent",
      "direction": "left-to-right",
      "pages": [1, 4, 7],
      "terminal_opacity": 0,
      "full_slide_edge_hold": true,
      "segmented_masks_forbidden": true
    }
  }
}
```

Record the intended direction in the page design when it differs across a deck. Check that direction in the rendered slide. The PPTX QA checks declared pages only. It verifies structural conditions that are deterministic: a native gradient exists, the final stop is fully transparent, the gradient shape reaches the relevant slide edges, and multiple large solid translucent rectangles are not used as a substitute. It cannot prove smooth perception, correct contrast, or ideal fade placement; those remain preview and contact-sheet review items.
