---
name: product-ppt
description: Build, revise, and quality-control professional product PowerPoint projects with source-truth locks, a mandatory approval of source-backed product introductions, slide copy, and narration, product identity/version control, real three-slide preview approval, editable PPTX production, fused product-environment backgrounds, per-slide background uniqueness, bounded parallel image generation, dependency invalidation, continuation state, and automated QA. Use for product launch decks, customer proposals, solution presentations, existing-deck rewrites, product-version swaps, background-heavy decks, or repeatable PPT production for UAVs, smartphones, medical devices, vehicles, industrial equipment, software, and other products.
metadata:
  version: "1.0.1"
---

# Product PPT

Use this Skill as the control plane for product presentation work. Keep product facts, identity, approval state, generated backgrounds, PPT authoring, and QA traceable across revisions.

## Core boundary

- Use `$ppt-master` as the embedded full-deck production engine after this Skill has locked requirements and approval.
- Use the Presentations skill or native PPTX tooling for small edits when that is the smaller reliable route.
- Keep domain-specific geometry and evidence rules in a domain pack. Do not hard-code every product category into the core workflow.
- Preserve user originals. Copy required sources to `<project>/source-staging/`; never move or overwrite originals unless explicitly authorized.
- An editable PPTX keeps audience-facing titles, body copy, specifications, tables, charts, annotations, and explanatory diagrams as editable PowerPoint objects by default. Photos, product renders, approved UI screenshots, and integrated scenes may be raster. An independently replaceable product image is a separate requirement; carry it forward when the user explicitly requests it or the agreed layout needs it.

## Required project controls

For multi-step file-producing work, initialize the project before production:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project init <project-dir> --name <name> --category <domain-pack>
```

Run `scripts/run.ps1 doctor --project <project-dir>` when Python or Node is not on `PATH`. The launcher discovers a user override, a normal PATH runtime, or the bundled Codex Python runtime in that order.

The command creates:

- `demand-lock.json`
- `asset-manifest.json`
- `visual-lock.json`
- `background-manifest.json`
- `deck-framework.json`
- `project-control.json`

Do not start batch image generation or final deck assembly while these files are missing or invalid. Read `references/control-files.md` when creating or changing locks.

## Workflow

1. **Interpret the request**
   - Identify whether the user wants discussion, outline, prompts, a three-slide preview, a complete PPTX, an existing-deck edit, QA, or a script.
   - Read the handoff before asking questions. For a new product deck, check all four intake items in `references/workflow.md`: product identity, audience and goal, selling points and evidence, and this round's deliverable. For a small edit, check the relevant items against the existing project.
   - Summarize the proposed direction and group only questions that could change the result, including material gaps outside the checklist. Confirm those decisions before producing the affected content. Carry forward decisions the user has already confirmed. Treat `先沟通` as a stop before file creation.
   - Follow the latest explicit correction.

2. **Resume or initialize**
   - Search for `project-control.json`.
   - Validate and reuse an existing project instead of rebuilding it.
   - Initialize a new controlled project when none exists.

3. **Lock demand and sources**
   - Lock audience, deliverable, page count, canvas, production profile, background mode and layout, uniqueness, page-number rule, prohibited colors/text, and source truth. When a full-bleed use-scene layout is selected for the deck, set `project set-demand <project> --background-layout full-bleed-scene` and mark every framework page `use_scene_background: true`, including specifications. See [Full-bleed scene layout](references/overlay-gradients.md#full-bleed-scene-layout).
   - For new or redesigned pages, read the relevant domain pack before choosing the visual approach. Use **Background and page visuals** below to choose by page purpose, then state the deck-level policy, affected pages, and any departure from the default. Preserve approved layouts and explicit user choices. Use the domain pack for product identity, evidence, and usage constraints.
   - When the user names an existing design reference, locate and inspect that material before choosing a substitute. In the framework or its work record, note the relevant page or frame and the design choice it informs. See `references/workflow.md`.
   - Register source files and authoritative product references with SHA-256 hashes.
   - Assign every asset a role; never treat product, accessory, station, packaging, payload, or combined-system images as interchangeable.

4. **Lock product and visual identity**
   - Apply the product identity rules from the selected domain pack.
   - Register the approved product reference set and `product_version`.
   - Record identity constraints that must remain stable across generated scenes.
   - A changed reference fingerprint automatically invalidates affected fused backgrounds and any approved preview.

5. **Approve the deck framework**
   - Author `deck-framework.json` before production image generation or PPT authoring.
   - For launch and product-introduction decks, draft a source-backed product introduction early, after the opening and before detailed features or specs. Explain what the product is, the audience need or use it addresses when supported, and the few documented traits that set up the rest of the deck. Fit the introduction to the approved page budget and audience knowledge.
   - Draft the actual audience-facing main title, subtitle, supporting content, and spoken narration for every page. Decide what the audience should remember and put each detail on the slide or in the narration accordingly. Record the page number, page task, and visual direction with the copy. Record a deliberate subtitle omission in the framework when the title carries the complete message.
   - Decide the required use-scene backgrounds page by page before composition. For a physical-product introduction or launch, default the cover and pages establishing use, installation or operation to a required scene; for digital products use the actual UI in its task context. Honor explicit page choices, including a scene behind specifications. Explain any exception by page purpose. Put the required page numbers in the framework handoff.
   - In `visual_direction`, state how the scene or other visual supports the page task and what audience-facing content stays editable. See `references/framework-gate.md` for the page contract and examples.
   - Present the complete framework with the actual slide copy and narration for explicit approval before visual production.
   - Require full framework approval for production background registration, formal preview, and PPT production. A user-requested exploratory sketch is scoped to that review and stays outside the production approval records.
   - Read `references/framework-gate.md` for schema, commands, partial reapproval, and invalidation rules.

6. **Plan pages and backgrounds**
   - Use the approved framework as the page roster.
   - Bind each background to a unique page, purpose, scene, composition, safe area, and product version.
   - When `background_uniqueness` is `unique_each_page`, reject exact duplicates, crops, mirrors, recolors, and perceptually near-identical scenes.
   - For the locked full-bleed scene layout, every page uses the same layer order: one edge-to-edge integrated scene, one full-slide native single-color gradient fading to `0%` before the product, and native editable text and data above it. Specifications follow this rule. In mixed layouts, use the same gradient construction where text needs contrast over a scene. Choose a direction that fits the page, including a bottom-to-top fade for text near the bottom edge.
   - Reject white studio backdrops, picture-and-color splits, flat padding baked into the artwork, and hard-edged overlay panels on a locked full-bleed scene page. Reframe or extend the environment to fill the canvas. Read `references/overlay-gradients.md` before authoring or reviewing this layout.

7. **Three-slide preview gate**
   - Name the review purpose when proposing or delivering a sample. Use consecutive pages to test a narrative sequence, and use representative page types to test the visual system. See `references/preview-and-backgrounds.md` for selection and reuse.
   - For a new deck over three slides, broad redesign, premium deck, new product version, or large generated-image batch, create a real three-slide visual-system preview PPTX using actual content.
   - Include an anchor, a dense page, and a breathing/scenario page, with rendered previews and a contact sheet. When a full-bleed deck includes a specifications page, use it as the dense sample. If the approved framework depends on a product-in-context image or a product UI/workflow, include a representative page of that kind in the sample. For a required preview of a one- or two-page project, use every page.
   - Check each sampled logical page marked `use_scene_background: true` against its rendered background: correct product, recognizable activity or use setting, one coherent main scene, and readable native text and data. Reject an inset or separate product on an unrelated backdrop. Apply the same visual check to exploratory samples; keep them outside formal approval.
   - Review the exact sample PPTX and its renders against the approved page directions in playback order. For a full-bleed scene layout, check the three layers on every sampled page and record the hash-bound scene, gradient, and editability findings before requesting approval. On cover and other anchor pages, check the first read, space between title and product, edge clearance or intentional crop, and useful context even when nothing overlaps. Correct mismatches in scene, identity, or required editability before requesting approval.
   - Stop and wait for explicit approval.
   - Do not generate the remaining backgrounds or full deck before approval.
   - Read `references/preview-and-backgrounds.md` for approval and invalidation rules.

8. **Produce**
   - After approval, generate the planned backgrounds. If six or more independent backgrounds are needed, use bounded parallel subtasks when supported.
   - Keep product/version locks, scene assignment, aggregation, image acceptance, PPT authoring, and final QA in the main task.
   - Do not delegate `$ppt-master` SVG page authoring; follow its serial rules.
   - Use the smallest production branch: small deliverable, add-on, native edit, or full `$ppt-master` production.

9. **Run QA**
   - Render the exact final PPTX and review every slide. Verify editable titles, parameters, tables, and charts where applicable. Check clipping, overlap, contrast, product identity, and page cleanliness. Keep production notes and provenance in speaker notes or work records. Preserve necessary units, conditions, and qualifications on the slide.
   - Record the review in `reports/slide-review.json`, then run `scripts/run.ps1 qa <project-dir> --pptx <deck> --phase final --strict`. See `references/qa.md` for the schema.
   - Preview QA derives the expected PPTX slide count from `preview_gate.preview_pages`; final QA uses the complete-deck page count.
   - The orchestrator validates locks, preview state, source and background hashes, product versions, duplicate/near-duplicate backgrounds, PPT page-to-background mapping, page count, canvas, prohibited text/colors, page numbers, external links, and required product-consistency approvals.
   - For `background.layout = full-bleed-scene`, QA blocks failures on every reviewed page: full-canvas embedded scene, one native single-color fade, editable text above it, and a matching rendered-page review. The package check rejects broad flat edge bands and large hard-edged fill panels. For other layouts, the `visual-lock.json` gradient setting still validates its declared pages.
   - Treat failures as blocking. Read `references/qa.md` for strictness and limitations.

10. **Deliver and continue**
   - Provide the PPTX, rendered previews, QA report, a background contact sheet when backgrounds were produced, and any remaining placeholders.
   - Record changed pages and run `scripts/run.ps1 project deliver <project-dir> --pptx <deck>` at handoff. Final QA verifies the file and review. The delivery command records the handed-off version.
   - On later edits, regenerate only affected assets and pages unless a global lock change requires full QA.

Read `references/workflow.md` for state transitions, commands, and failure recovery.

## Product-version rule

Register or update the product with:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project set-product <project-dir> --product-id <id> --version <version> --reference <file> --identity-status approved
```

The authoritative reference fingerprint is the real version boundary. If the bytes of an approved reference change, treat it as a new product state even when the typed version label did not change.

Never repair an obsolete fused background by overlaying the new product. Regenerate it from the latest reference set.

## Background and page visuals

Choose the visual by what the audience needs to learn on that page:

- **Use in context:** when the environment, installation, or use is part of the message, prefer a coherent image that shows the product and context together. Use a suitable authorized photo or render, or create a reference-guided integrated image. Preserve the product version and plausible scale, placement, lighting, and contact with the environment. A flat studio shot or an isolated product pasted over scenery does not fulfill an approved in-context scene. Illustrative scenes cannot establish a real deployment, test result, or capability.
- **Product appearance or structure:** prefer the angle and treatment that reveal the required detail, such as a studio view, close-up, source-backed section, or replaceable product image. Use a separate product layer when the user requires it, the page calls for a studio/catalog view, or an agreed fallback is needed after integrated images fail identity review. State the reason in the page direction when departing from an in-context requirement.
- **Presenting headline specifications:** decide what the audience should remember first. Give the lead metrics (typically one to three) the largest numeric type, keep units and material test conditions adjacent, and group secondary specifications by meaning with spacing, alignment, and quieter text. Use native editable objects. When the layout is meant to read as a launch slide, let whitespace do the grouping and omit grid lines, repeated rules, or detached panels that make the page read as a table. With the full-bleed scene layout, keep the required scene and gradient subordinate to the data and product. A studio view is available only for a different approved layout.
- **Reference, evidence, or digital workflows:** use an editable table when exact lookup, multiple configurations, or row-by-row comparison is the task. Choose charts or diagrams when relationships are the message and approved screenshots or faithful captures when the actual software workflow is the message. Keep explanatory labels and data editable. A plain canvas is suitable when an environment adds no useful information.

Lock one project-level background mode and scope with the existing controls. Use `fused-environment` for product-in-context backgrounds, `independent-product-layer` for replaceable product images, `corporate-background` for company or institutional presentation content, or `none` when no background imagery is required. For mixed page purposes, use `key-pages` and specify the required background pages in the framework. Reserve `all-pages` for an actual background requirement on every page. Register the backgrounds used on planned background pages and review their product consistency. Apply each relevant domain pack's stricter identity and evidence rules.

## Domain packs

Use one pack per primary product, and load only the relevant reference:

- UAV and low-altitude aircraft: `references/domain-uav.md`
- Smartphones and consumer electronics: `references/domain-smartphone.md`
- Medical devices and cold-chain products: `references/domain-medical-device.md`
- Vehicles: `references/domain-vehicle.md`
- Industrial equipment: `references/domain-industrial-equipment.md`
- Software and SaaS: `references/domain-software.md`
- Unknown or mixed products: generic rules in `references/domain-packs.md`

## Quality boundary

Automated QA can prove file identity, mappings, values, required approvals, and similarity thresholds. It cannot prove subjective visual excellence or perfect physical geometry in a generative image.

For near-industrial product accuracy, use controlled 3D renders, Alpha/mask compositing, or deterministic product cutouts; use generative AI for environment, lighting, and atmosphere only.

## Companion skills

- `$ppt-master`: full new deck or broad redesign after locks and preview approval.
- Presentations: native PowerPoint reading, creation, rendering, and layout-preserving edits.
- `$image-prompt`: production-ready image prompts.
- Domain-specific skills such as `$uav-ppt` or `$uav-real`: specialized content and visual rules layered on this core.
