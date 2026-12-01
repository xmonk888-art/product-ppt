# Product PPT Workflow

## Contents

- State model
- Intake and resume
- Lock order
- Framework gate
- Preview gate
- Production branches
- Change invalidation
- QA and delivery
- Failure recovery

## State model

```text
received -> locked -> inventoried -> frameworking -> awaiting-framework-approval
                                            -> planned -> previewing -> awaiting-approval
                                                       -> producing -> qa -> delivered
                                                       \-> blocked
```

Record the current state in `project-control.json`. Never claim a later state before its files and gates exist.
Mutation commands advance the state automatically and append `state_history`. Framework approval changes `awaiting-framework-approval` to `planned`. Preview approval changes `awaiting-approval` to `producing`. A framework-invalidating change returns the project to `frameworking`.

## Intake and resume

1. Accept a project folder with state and sources, the latest PPTX with marked changes, or a short brief and source files. If no usable material has been shared, ask which handoff form is available or where the existing project folder is. Identify the latest approved version and compare it with newer material before production.
2. Review the material against the four intake items below for a new product deck. For a continuation, use the latest approved deck and project locks to carry forward settled decisions. For a narrow edit, focus on the requested change, target pages, and elements to preserve.
3. In one short reply, state the proposed focus, the intended audience and outcome, and what this round will deliver. Ask only about gaps that could change the result. Include consequential uncertainties outside the checklist, and explain the choice if the answer depends on two conflicting sources or approaches.
4. When the user has already specified the direction and scope, use that as confirmation. If a material decision is unresolved or the proposed direction changes what the user asked for, confirm it before producing the affected pages or assets. Use the existing framework approval to confirm the narrative or page plan where applicable. Record unresolved facts as `[待确认]` and continue independent work within scope. Treat `先沟通` as discussion only.
5. When an existing project has `project-control.json`, validate and reuse its locks. For a new authorized file-producing project, initialize the locks after intake. Select the appropriate path for discussion, a one-to-three-page deliverable, an add-on, a layout-preserving edit, a complete deck, or QA only.

### New product intake

Check all four items. Use the question examples only when the material leaves a meaningful gap. Combine related questions and omit points the user has already settled.

| Check | What to establish | Example when a decision is missing |
|---|---|---|
| Product identity | Product name, model, version, authoritative product images, and standard versus optional accessories when shown. | 这次以哪个型号和版本为准？图里的底座是标配还是选配？ |
| Audience and goal | Who will see it, where it will be used, and what the audience should understand, decide, or do afterward. | 这份是给客户选型还是发布会介绍？希望对方看完做什么？ |
| Selling points and evidence | The main selling points for this audience and the source for each key claim or figure. Resolve discrepancies in specifications, tests, and photos. | 这次最想突出哪项优势？两份续航数据分别对应什么条件，这页用哪个口径？ |
| Deliverable for this round | The current stopping point, such as a framework, sample, or editable PPTX, plus any required template, language, page count, and content constraints. | 这轮先看页面框架，还是已经确定要进入样稿？有指定模板或必须出现的内容吗？ |

Record confirmed scope and sources in the project locks. Save the handoff summary and any unresolved items in the project work record when producing files.

### User-named design references

- Open the exact reference the user supplied or named. Check attachments, links, the current project, and the known relevant archive or local file location before assuming a public equivalent. Inspect the relevant rendered PPT or PDF pages, screenshots, or video frames. A filename or event name alone is insufficient to verify the reference.
- Record the identifier and version if known, the page or timestamp, what the user wants to borrow, and the concrete application to this deck. Examples include the size relationship between a lead metric and its explanation, the way a product is framed, and the order of the opening pages. Put the locator in the framework or its supporting work record. Keep styling references separate from product facts.
- If the named item is unavailable or several plausible versions imply different directions, state what is available and identify any substitute as such. Ask for a locator or choice only when it changes the design materially. Continue independent framework work using the authoritative product materials.

## Lock order

Create and validate in this order:

1. `demand-lock.json`
2. `asset-manifest.json`
3. `visual-lock.json`
4. `deck-framework.json`
5. `background-manifest.json`

The order is intentional: later files depend on earlier decisions.

Recommended commands:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 doctor --project <project>
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project init <project> --name <name> --category generic
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project set-demand <project> --audience <audience> --page-count 20 --canvas 16:9 --profile premium --background-mode <selected-mode> --background-scope <selected-scope> --background-uniqueness <selected-uniqueness>
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project register-asset <project> <file> --role product-reference --authoritative
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project set-product <project> --product-id product-main --version v1 --reference <file> --identity-status approved
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project set-framework <project> --file <framework-draft.json>
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project framework <project> --status approved --note "User approved complete framework"
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project validate <project> --verify-files
```

## Framework gate

Approve the complete framework and actual slide copy before production image generation or PPT authoring. See `preview-and-backgrounds.md` for user-requested concept sketches. Draft the product introduction from the documented product, then write each page's main title, subtitle decision, supporting content, and spoken narration. The framework must match the locked page count and contain the applicable page fields. Production background registration and formal preview are blocked until approval. Read `framework-gate.md` for the schema and reapproval rules.

## Preview gate

Require a preview when any condition is true:

- page count exceeds three;
- broad redesign;
- premium profile;
- new product reference fingerprint;
- more than five generated backgrounds;
- background mode or visual system changes.

The script requires a preview for projects over three pages, premium projects, and replacement of an already locked product fingerprint. For other preview triggers, record the decision via `project set-demand <project> --require-preview`. For a project with one or two pages, the sample contains all project pages.

Choose the sample by its review purpose and label it when sharing. Render the formal sample PPTX and review it in playback order. Apply the anchor composition, scene, product or UI identity, editable object, and background coverage checks in `preview-and-backgrounds.md` before requesting approval. Pass project page numbers and images in that same order. Record the approval note only after explicit user approval.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project preview <project> --status approved --pages 1,8,15 --deck <preview.pptx> --images <p1.png>,<p8.png>,<p15.png> --note "User approved"
```

Approval stores the ordered sample pages and PPTX/image fingerprints along with the demand, visual, product, and framework fingerprints. A later incompatible change invalidates it automatically.

## Production branches

### Small deliverable

Create only the requested one to three pages. Keep text and shapes editable and render a same-name preview when possible.

### Add-on or native edit

Open the latest deck, preserve unrelated user edits, update only affected pages, and save a new version unless overwrite is explicitly authorized.

### Full production

After preview approval:

1. Freeze the page and background roster.
2. Generate independent backgrounds with bounded concurrency when there are at least six.
3. Aggregate and QA all images in the main task.
4. Enter `$ppt-master` for serial page production.
5. Return to this Skill for combined final QA.

## Change invalidation

| Change | Invalidate framework | Invalidate preview | Invalidate backgrounds | QA scope |
|---|---:|---:|---:|---|
| Product reference fingerprint | yes | yes | all dependent fused images | full |
| Product version label only | yes when state changes | yes when state changes | dependent fused images | full |
| Canvas/master | yes | yes | only when baked into background | full |
| Palette/fonts | no | yes | only when baked into background | full |
| Background mode | yes | yes | affected set | full |
| Page count/order | yes | yes | page mappings | full |
| One page subtitle/narration/core content with the same visual direction | changed page only | no | no | page + neighbors |
| One parameter value | changed page only | no | no | parameter pages |
| One local background | no | no | changed page | page + full similarity set |

Use product fingerprints rather than filenames to determine whether a product actually changed.

## QA and delivery

Render the final PPTX, review each page, and write the slide-review record described in [QA](qa.md).

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 qa <project> --pptx <deck> --phase final --strict
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/run.ps1 project deliver <project> --pptx <deck>
```

Run the second command only when handing off the passing version. It rechecks the deck and review fingerprints against the current locks. Include:

- final PPTX;
- rendered slide previews/contact sheet;
- background contact sheet;
- `reports/qa-report.json` and `reports/qa-report.md`;
- unresolved placeholders and stated visual limitations.

## Failure recovery

| Failure | Response |
|---|---|
| Missing runtime dependency | use structural fallback and report skipped check |
| Product geometry drift | reject image and regenerate from approved references |
| Background near-duplicate | assign a materially different scene/composition |
| Renderer unavailable | run iteration QA and report visual review as pending |
| Same tool fails twice | change method |
| Source fact missing | use `[待确认]`; never invent |
| Existing deck fragile | save a new version and restrict edits |
