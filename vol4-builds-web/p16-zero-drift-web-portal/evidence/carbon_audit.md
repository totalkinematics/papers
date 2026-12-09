# Carbon Backend Forensic Audit — Paper 16 (`p16-zero-drift-web-portal`)

**Target Paper:** Paper 16 (`vol4-builds-web/p16-zero-drift-web-portal`) — *Zero-Drift Scientific Web Portals: Commit-Pinned Quantized CAD Streaming, Hash-Strict Static Security, and Automated UI-Smell Verification for `totalkinematics.tech`*
**Auditor Role:** Gemini 4 Carbon (High) — Lead Backend Forensic Researcher & Citation/Evidence Verifier
**Audited Inputs:**
- `vol4-builds-web/p16-zero-drift-web-portal/evidence/dossier.md` (397 lines)
- `vol4-builds-web/p16-zero-drift-web-portal/paper_meta.json`
**Primary Ground-Truth Repositories, Tooling & Audit Reports Cross-Checked:**
- Hardened pre-export portal branch (`site-full-r4`): commit **`65bfe3ff23459f53cadc77438bb33fa7ee69eec7`** (`65bfe3f`, vs production `main` @ `44df4e4`)
- Deterministic UI-smell static analysis & hook toolchain: `bin/lint-ui-smells.mjs` (`559` LOC), `hooks/ui-smell-guard.py` (`256` LOC), and `skills/ui-smell-audit/SKILL.md` (`86` LOC)
- Blind pre-export audit reports (`deep-site-preexport-carbon.md`, `deep-site-preexport-opus.md`, `fix-r4-site-preexport-hardening.md`) and live upstream robot worktrees (`tk1`, `hand1`, `glove1`, `dog1`)

---

## 1. Claim-by-Claim Grounding & Discrepancy Table

Every LOC figure, byte count, SHA-256 digest, line reference across all 23 `scripts/checks.mjs` gates (`L230..L1594`), quantized payload metric, and architectural claim in `p16-zero-drift-web-portal/evidence/dossier.md` was audited directly against `65bfe3f`. All file line counts, asset byte totals (`3,833,796 B`), brand SVG SHA-256 hashes, and CSP script hashes in `dossier.md` verified **100% exact**. Below are the concrete technical discrepancies, terminology collisions, and omissions that Neon MUST correct before drafting the LaTeX manuscript.

| # | Dossier Location | Neon Dossier Claim | Verified Primary-Source Ground Truth at `65bfe3f` | Severity & Required Manuscript Correction |
|---|---|---|---|---|
| **D1** | `dossier.md:91` (§2.2, `export_scene.py` bullet) | Claims pre-export hardening *"added `sphere` prop shape support"* in `scripts/export_scene.py`. | **Half-implemented pipeline bug — exporter emits `'sphere'`, but the Three.js client (`src/scripts/run.ts`) NEVER implemented `'sphere'`!** Specifically: (1) `scripts/export_scene.py:389-390` writes `{"shape": "sphere", "size": [round(2.0 * prop.size[0], 4)]}` (a **1-element diameter** array, whereas `cylinder` stores `[radius, height]`, and `export_scene.py:458-459` `"layout"` schema comment still omits `sphere`); (2) `src/scripts/run.ts:12-13` types `shape: 'cylinder' | 'box'` only; (3) `run.ts:186` computes `thing.size[2]` (`undefined` -> `NaN` on a 1-element `sphere` array); and (4) `propGeometry()` (`run.ts:291-298`) checks `if (shape === 'cylinder')` and falls through `else` to `new THREE.BoxGeometry(x, y, z)` with `y = undefined, z = undefined` (Three.js default `1.0 m`), rendering a **`diameter × 1 m × 1 m` giant box** instead of a sphere! (Committed `public/scene/scene.json` uses `pick-named` with cylinders/boxes only, so live assets are unaffected.) | **MAJOR (False End-to-End Feature Claim):** **Do NOT claim end-to-end `sphere` prop rendering works at `65bfe3f`!** Document accurately that `export_scene.py:389-390` added exporter serialization for MuJoCo sphere geoms, while flagging the client-side `run.ts:12-13, 186, 291-298` `SphereGeometry` schema gap as a textbook schema-coupling lesson (§3.1). |
| **D2** | `dossier.md:69` vs Table 2.3 (`dossier.md:100-105`) | Line 69 states *"gzip achieves 73.5%–80.7% compression across the four models (packing geometry to 19.3%–26.5% of already-quantized raw bytes)"*, while Table 2.3 header says `Raw -> .gz (Ratio)` and prints `(19.3%)`, `(26.5%)`, and `(80.7%)` for `tk1/motion.bin.gz` (`64,088 / 79,380 = 80.7%` *remaining*, i.e., *only* `19.3%` space reduction!). | **Metric terminology collision (`80.7%` means opposite things in prose vs. Table 2.3!):** In `dossier.md:69`, `80.7%` is **space savings** ($1 - B_{\text{gz}}/B_{\text{raw}}$ on `tk1/model.bin.gz`: $1 - 713{,}057 / 3{,}697{,}476 = 80.715\%$). In Table 2.3 (`:100`), `(80.7%)` is **compressed size fraction** ($B_{\text{gz}}/B_{\text{raw}}$ on `tk1/motion.bin.gz`: $64{,}088 / 79{,}380 = 80.736\%$), and neither is standard **compression ratio** ($B_{\text{raw}}/B_{\text{gz}}$)! | **MODERATE (Information-Theory Notation):** Standardize Table 2.3 and prose across three unambiguous symbols: **Compressed Fraction** $B_{\text{gz}}/B_{\text{raw}}$ (`19.3%–26.5%` on quantized `Uint16` geometry; `28.4%–86.8%` on `Float32` motion), **Space Savings** $1 - B_{\text{gz}}/B_{\text{raw}}$ (`73.5%–80.7%` on geometry), and **Compression Ratio** $R = B_{\text{raw}}/B_{\text{gz}}$ (`3.77×–5.19×` over quantized `Uint16`, or **`7.54×–10.38×`** end-to-end vs unquantized `Float32` vertex/edge coordinates). |
| **D3** | `dossier.md:127-129, 374-375` | Anchors upstream custom-robot delta against the morning pre-export snapshot (`dog1-cad-docs-r6` at `8.88 kg` HEAD / `8.94 kg` dirty; `tk1` `$9,816` / `$13,497`; `hand1` `$541.48`; `glove1` `479 MPa` hold). | By Dec 8 evening, the upstream robot repositories advanced cleanly beyond `r6` (see exact SHA sync table in §2.2): `dog1` committed the `8.94 kg` CAD mass cleanly (`dog1-cad-docs-r10` @ `27fecef`, `$2,506.45` BOM, `0.43 m/s` trot), `tk1` reached `744e8cc0` / `96587d73` / `14990fa5` (`21.8 kg` CAD, `$9,816` robot / `$13,497` build-ready, `7` KineBench tasks), `hand1` reached `764b939` (`55` STLs / `71` printed parts, `$541.48` BOM), and `glove1` reached `3239eae` (`$676.77` BOM, powered-wear/print hold still active at `479 MPa` peak carriage stress). | **MODERATE (Cross-Volume Sync):** Update the upstream pending re-export table in Paper 16 so it matches Volumes 1–3 (`p01`–`p14`) exactly while keeping `totalkinematics.tech`'s frozen committed `public/*/model.json` provenance pins (`88088bd2`, `2c9fa0bd`, `e5a7f6d6`, `29248a8e`) crystal clear. |
| **D4** | `dossier.md:173-180` & `dossier.md:274` | Table 3.3 reports WCAG contrast only against opaque `--bg` (`#0b0b0c`), `--bg-2` (`#111113`), and `--bg-3` (`#161619`), and `dossier.md:274` quotes `fix-r4` generically saying mobile scrims were raised to `0.92` alpha (`>= 4.71:1`). | **Two subtle precision gaps:** (1) `src/components/Design.astro:35` uses `background: rgb(11 11 12 / 0.92)` (`--bg` at `0.92`), whereas `src/components/Intelligence.astro:71` uses `background: rgb(17 17 19 / 0.94)` (`--bg-2` at **`0.94`**, not `0.92`!). Composited directly over worst-case solid bright `#edebe5` (`--ink`) WebGL wireframes: `Design.astro` yields `#1d1d1d` -> `--ink-3` (`#85837e`) = **`4.81:1` (`>= 4.5:1` AA PASS)**, and `Intelligence.astro` yields `#1e1e20` -> `--ink-3` = **`4.71:1` (`>= 4.5:1` AA PASS)**. (2) Conversely, `src/components/Nav.astro:68-78, 123` sets `.nav::before { opacity: 0 }` when unscrolled at the top of the page while `nav a` (`13px`) uses `--ink-3` (`5.49:1` on `--bg`, relying spatially on `hero` camera `shift: 0.17` keeping `tk1` left of the top-right nav links unless a user orbit-drags the wireframe underneath). | **MINOR (Exact Alpha & Worst-Case Scrim Math):** Include the exact alpha-composited worst-case WebGL wireframe contrast proof (`0.92` on `--bg` -> `4.81:1`; `0.94` on `--bg-2` -> `4.71:1`) in Table 3.3, and note the unscrolled `Nav.astro` spatial separation nuance. |
| **D5** | `dossier.md:190` | States mobile/landscape sticky-scroll behaviour releases at short viewports (`max-height: 560px` / `440px`). | Verify exact breakpoint distinction in `src/styles/global.css` and `src/components/Intelligence.astro`: `global.css:252` releases `.solid` section sticky/min-height lock at `@media (max-height: 440px)` (extreme landscape phones), whereas `560px` is the height threshold inside `Intelligence.astro` / `Design.astro` layout adjustments. Also note `html.no-webgl` and `html.no-js` still retain `min-height: 160svh` (`Design.astro:18`) and `240svh` (`Intelligence.astro:28`) blank scroll spacers when WebGL is absent. | **MINOR (CSS Media-Query Precision):** Cite `@media (max-height: 440px)` for `global.css:252` and mention the `no-webgl`/`no-js` scroll-spacer trade-off as a clean future refinement. |
| **D6** | `dossier.md:277-325` (§6 UI-Smell Static Linter) | Presents `lint-ui-smells.mjs` (`0` warnings on `totalkinematics.tech`) without stating the syntactic scope boundary of Rule 1's markup matcher or `ui-smell-guard.py`'s duplicate-snippet behaviour. | **Crucial formal-methods nuance:** Rule 1 (`eyebrow-mono-caps` in `bin/lint-ui-smells.mjs:308-322`) detects utility-class combinations (`font-mono` + `uppercase` + `tracking-*` + `text-xs`/`text-[10px]`) in markup, **not** cross-file Astro `<style>` rule resolution! In `totalkinematics.tech`, `src/styles/global.css:140-147` defines semantic `.mono` (`font-family: var(--mono); font-size: 11px; letter-spacing: 0.04em; text-transform: uppercase`) used on functional indices/controls (`KineBench.astro:28` `01..04`, skip link, pause button, footer). That is why `lint-ui-smells.mjs` reports `0` warnings without needing `// ui-smell-ok:` suppressions, and why `SKILL.md` pairs the fast O($N$) lexical AST-free linter with a mandatory human/semantic pass! | **MODERATE (Soundness/Completeness Framing):** Explicitly frame `lint-ui-smells.mjs` + `ui-smell-guard.py` + `SKILL.md` as a **two-tier lexical + semantic verification architecture**, explaining why lexical utility-class rules have near-zero latency (`< 50 ms` inside `PostToolUse` hooks) while semantic review governs custom stylesheet typography. |

---

## 2. Fresh-Commit Delta Sync (`main` `44df4e4` -> `site-full-r4` `65bfe3f` & Upstream Robot Repos)

### 2.1 Portal Repository Commit State (`totalkinematics.tech`)
- **Production `main` (`origin/main`):** `44df4e4` (initial live portal deployment).
- **Hardened Audit Head (`audit20261207/site-full-r4`):** **`65bfe3ff23459f53cadc77438bb33fa7ee69eec7`** (`65bfe3f`, clean working tree, `0` uncommitted modifications).
- **Cumulative Pre-Export Hardening Stack (`44df4e4..65bfe3f`, 4 commits):**
  1. `7d60f47`: Initial audit hardening across `tkmodel.py`, `csp.mjs`, `kinebench.mjs`, `stage.ts`, `run.ts`, `checks.mjs`, and accessibility/CSS tokens.
  2. `a272f5f`: R2 loop fixes across `tkmodel.py` bounds validation, CSP header parity, and Playwright checks.
  3. `b22026f`: R3 pre-export pipeline gates (`export_scene.py`, `kinebench.ts`, `stage.ts` retry/loadgen guards).
  4. `65bfe3f` (*"fix(site): close all R3 council findings across KineBench deck, stage, tkmodel, CSP, and checks"*): Closed all 10 R3 council findings — KineBench `.deck.waiting` scroll-gate pause/Space/touch-dwell invariants (`main.ts:390-545`, `checks.mjs:1305-1589`), `stage.ts` WebGL context-loss recovery & off-screen render throttling, `tkmodel.py` `os_byte=3` deterministic gzip header + NaN/Inf/degeneracy checks (`34` pytest cases in `scripts/test_tkmodel.py`), `csp.mjs` strict single-line directive/token validation (`17` `node:test` cases in `scripts/csp.test.mjs`), and `kinebench.mjs` oracle ground-truth cross-validation (`26` `node:test` cases in `scripts/kinebench.test.mjs`).
- **Asset Payload Invariance Across `44df4e4..65bfe3f`:** Total `public/` payload is **`3,833,796` bytes** (`3.83 MB` decimal / `3.66 MiB` binary; `1,978,511` bytes across the 10 `.bin.gz` geometry + motion streams). Zero binary assets were regenerated during `44df4e4..65bfe3f` because upstream robot audits were running concurrently and `glove1` holds an active pre-print hold.

### 2.2 Exact Provenance Pin vs. Live Dec 8 Upstream Robot Delta Table

Paper 16's central thesis is **explicit commit-pinned zero-drift provenance**: rather than silently serving floating marketing copy, every exported asset embeds its exact source commit SHA in `public/<model>/model.json`, `public/scene/scene.json`, and `src/data/kinebench.json`, making upstream engineering evolution mathematically auditable down to the exact diff.

| Platform | Pin in `public/<id>/model.json` (`65bfe3f`) | Displayed on `site.ts` (`65bfe3f`) | Latest Verified Upstream Commit (Dec 8 Evening) | Verified Upstream Metrics at Latest Commit | Re-Export Gate Status |
|---|---|---|---|---|---|
| **`tk1`** | `88088bd2` (+ `scene.json` / `kinebench.json` @ `f1b3f390`) | `1.12 m`, `21.8 kg` (CAD), `22 + 4 servos`, `6` KineBench tasks (`pick`..`walk-pick`) | `744e8cc0` (`cad-spec-r12`), `96587d73` (`sim-kinebench-ios-r21`), `14990fa5` (`power-bom-docs-r22`) | `1.12 m`, `21.8 kg` CAD (`23.0 kg` target w/ harness), `$9,816` robot BOM (`$13,497` build-ready), `12.48 Nm` peak `hip_roll` (`1.92×`), **`7` KineBench tasks** (added `place-in`) | Ready once `tk1` branches merge to `tk1/main` (fix `run.ts` `sphere` geom if ball tasks exported). |
| **`hand1`** | `2c9fa0bd` | `18` joints, `70` printed parts, `$529` BOM | `764b939` (`hand1-cad-guide-r14`) | `18` joints (`8` active motors), `55` unique STLs / **`71` printed parts** (`+1` `tendon_guard.stl`), **`$541.48` BOM** (`+$12` `24 V` -> `5 V` buck) | Ready on `hand1` merge (`70 -> 71` parts, `$529 -> $541`). |
| **`glove1`** | `e5a7f6d6` | `13` joints, `Bare` fingertips, `120 ms` release | `3239eae` (`glove1-cad-docs-r12`) | `13` sensed DoF (`5` backdrivable motors), `120 ms` release, **`$676.77` BOM**; **ACTIVE POWERED-WEAR / PRINT HOLD** (`479 MPa` peak carriage bending stress vs `50 MPa` PETG yield) | **BLOCKED BY ENGINEERING HOLD** — do not re-export as build-ready until carriage redesign closes. |
| **`dog1`** | `29248a8e` | `12` joints, `7.5 kg` (CAD), `0.43 m/s` simulated trot | `27fecef` (`dog1-cad-docs-r10`) | `12` joints (Dyneema capstan), **`8.94 kg` committed CAD mass** (`7.53 -> 8.94 kg` after counting stator/rotor/bearing internals), `0.43 m/s` trot, **`$2,506.45` BOM** | Ready on `dog1` merge (`7.5 kg -> 8.9 kg` CAD mass). |

---

## 3. Adversarial Counterexamples & Edge Cases Worth Highlighting

These six deep technical findings turn Paper 16 from a web-engineering showcase into a rigorous computer-graphics, security, and formal-verification systems paper:

### 3.1 Schema-Evolution Hazard in Coupled CAD/MuJoCo Exporters (`export_scene.py:389-390` vs `run.ts:12-13, 186, 291-298`)
- **The Subtle Bug:** When `export_scene.py` added `elif prop.shape == "sphere": size = [round(2.0 * prop.size[0], 4)]`, no shared JSON Schema or TypeScript union check linked Python's `export_scene.py` to `src/scripts/run.ts`. Because `run.ts:291-298` wrote `if (shape === 'cylinder') ... else new THREE.BoxGeometry(x, y, z)` (an **open `else` fallback** rather than an exhaustive `switch` with `satisfies never`), any exported `'sphere'` silently:
  1. Evaluates `thing.size[2]` (`run.ts:186`) as `undefined` (`NaN` Z-offset arithmetic if touched before trajectory override);
  2. Instantiates `new THREE.BoxGeometry(diameter, undefined, undefined)` -> Three.js defaults `height = 1, depth = 1`, drawing a **`diameter × 1 m × 1 m` monolith**; and
  3. Mixes radius vs. diameter conventions (`cylinder` stores `[radius, height]`, `sphere` stores `[diameter]`).
- **Why Reviewers Will Love This:** It provides an authentic, self-audited counterexample proving *why* untyped JSON boundaries between Python physics exporters and TypeScript WebGL stages require exhaustive discriminated unions (`default: { const _exhaustive: never = shape; throw ... }`) and cross-language contract tests (`scripts/test_tkmodel.py` <-> `scripts/checks.mjs`).

### 3.2 Atomic Manifest/Binary Skew Under Rolling Edge Deploys (`stage.ts:5-8, 566-573` vs `tkmodel.py:329`)
- **Mechanism:** `tkmodel.py:329` writes `"bytes": len(blob)` (the exact uncompressed byte length of `model.bin`) into `model.json` specifically to validate binary integrity. Yet `stage.ts:5-8` omits `bytes` from `interface Manifest`, and `loadModel()` (`stage.ts:566-573`) fetches `model.json` and `model.bin.gz` concurrently via `Promise.all([retried(() => fetchJson(...)), retried(() => fetchBinary(...))])` under `Cache-Control: public, max-age=300` (`public/_headers:16`).
- **Adversarial Failure Mode:** During an atomic CDN edge rollover from commit $C_1$ to $C_2$, an edge POP or browser cache can serve `model.json` ($C_2$) alongside `model.bin.gz` ($C_1$). Because `retried()` wraps individual `fetch*` calls *inside* `Promise.all` rather than wrapping `new Model(manifest, geometry)`, `new Uint16Array(buffer, byteOffset, count)` throws an **uncaught, unretried `RangeError`** (or worse, silently decodes shifted vertex coordinates if $C_1$'s buffer happens to be larger than $C_2$'s offsets!). Verifying `geometry.byteLength === manifest.bytes` (or content-addressed `/tk1/model.<sha8>.bin.gz` URLs) closes rolling-deploy skew completely.

### 3.3 Gzip Magic-Byte Sniffing vs. CDN Double-Compression (`stage.ts:449-469` & `tkmodel.py:428-445`)
- **Subtlety Worth Highlighting:** Static hosts (Cloudflare Pages, S3/CloudFront, Nginx) notoriously mishandle pre-compressed `.bin.gz` files — some strip `Content-Encoding: gzip` and serve raw gzip bytes, while others apply transparent HTTP `Content-Encoding: gzip` decompression before JavaScript sees the `Response` body.
- **`totalkinematics.tech`'s Exact Invariant:**
  1. On the producer side, `tkmodel.py:428-445` (`write_gzip`) sets `mtime = 0` and patches RFC 1952 header byte 9 (`OS = 0x03` Unix) so identical CAD geometry produces **bit-identical SHA-256 `.bin.gz` archives across macOS, Linux, and Windows**.
  2. On the consumer side, `stage.ts:453-458` inspects the first two bytes of the `ArrayBuffer` (`view[0] === 0x1f && view[1] === 0x8b`) *after* `fetch()` resolves, piping through `DecompressionStream('gzip')` **if and only if** the RFC 1952 magic header is still present!
  3. *Edge-case proof:* Could raw uncompressed `model.bin` accidentally begin with `0x1f 0x8b` (`Uint16` LE `0x8b1f = 35,615`)? If `meshes[0].vertices[0].x` quantized to `35,615`, raw uncompressed bytes would start with `0x1f 0x8b`! Note this sharp theoretical collision ($1 / 65{,}536$ probability on raw un-gzipped fallback): checking `response.headers.get('content-encoding')` or comparing `buf.byteLength === manifest.bytes` *before* magic-byte sniffing makes decompression **100% collision-free** even if quantized vertex `0` equals `35,615`!

### 3.4 Quantization Error Bound & Degenerate-Axis Collapse Proof (`tkmodel.py:120-165` vs `stage.ts:52-66`)
- **Mathematical Bound:** Each mesh part $m$ is quantized independently onto a local 16-bit integer grid $q \in \{0, \dots, 65535\}^3$ over its tight local bounding box $[b_{\min}, b_{\max}] \subset \mathbb{R}^3$. The worst-case per-axis reconstruction error is:
  $$\|\hat{p} - p\|_\infty \le \frac{\max_i (b_{\max,i} - b_{\min,i})}{2 \times 65535} = \frac{L_{\max}}{131{,}070}$$
  For a $0.5\text{ m}$ limb link, $\|\hat{p} - p\|_\infty \le 3.81\ \mu\text{m}$ ($3.8 \times 10^{-6}\text{ m}$), which is **$26\times$ finer** than consumer FDM/SLA 3D-printer tolerances ($\sim 100\ \mu\text{m}$) while achieving $2\times$ raw byte reduction over `Float32` (`6 B` vs `12 B` per vertex) *before* deflate, and **`7.54×–10.38×`** total reduction after `gzip -9` (`3.77×–5.19×` deflate gain from high delta locality on sorted CAD tessellations).
- **Planar/Collinear Guard:** If a CAD part is a zero-thickness sheet ($b_{\max,z} = b_{\min,z}$), naive $(p_z - b_{\min,z}) / (b_{\max,z} - b_{\min,z})$ divides by `0` (`NaN`). `tkmodel.py:132` guards `span = np.where(raw_span > 0, raw_span, 1.0)` so zero-span axes quantize deterministically to `0` and reconstruct cleanly via `b_min + (q / 65535) * (b_max - b_min) = b_min + 0 = b_min`.

### 3.5 Ground-Truth Simulation Scoring vs. LLM Self-Report Hallucination (`scripts/kinebench.mjs` + `src/data/kinebench.ts`)
- Highlight the two-stage anti-hallucination architecture:
  1. In `tk1`'s KineBench harness, an LLM agent driving MCP tools (`look`, `locate`, `walk_to`, `turn`, `pick`, `place`) can claim `"Done: holding the yellow block"` while empty-handed or holding the red block. The simulation scores **exclusively from MuJoCo contact/weld & world-Z state**, never from the model's text reply.
  2. Even further, `totalkinematics.tech` refuses to trust `src/data/kinebench.json` blindly at build time: both `src/data/kinebench.ts:59-145` (Astro SSG build) and `scripts/kinebench.mjs` (`26` adversarial mutation tests in `scripts/kinebench.test.mjs`) re-parse every oracle task's `instruction`, `score`, `passed`, and `detail` (`holding the <target>`, stop-distance regex `< 0.50 m` threshold, non-empty SHA/seed), aborting the site build if an exported trace contradicts task success criteria!

### 3.6 Other Subtle Pre-Export / Build Details Worth Citing Precisely
- **`export_robot.py:97` Keep-Out Tessellation Classification:** Checks `component.solid is not component.clash_solid` to assign `0.4 mm` coarse tolerance to off-the-shelf vendor parts vs `0.25 mm` fine tolerance to custom parts; in newer `tk1` (`r5+`), custom mounts with conservative `clash_solid` keep-out envelopes (e.g., phone mount, D435i bracket) also satisfy `solid is not clash_solid` and thus receive `0.4 mm` tessellation unless filtered by `vendor` metadata.
- **`.github/workflows/ci.yml:20, 21, 29, 32` Supply-Chain Pinning Boundary:** While `public/_headers` enforces zero-`unsafe-inline` SHA-256 `script-src` hashes at the HTTP edge, `.github/workflows/ci.yml` still references mutable major tags (`actions/checkout@v4`, `actions/setup-node@v4`, `actions/setup-python@v5`) and unpinned `pip install numpy pytest` in the Python unit-test job. Noting this distinguishes **runtime browser supply-chain zero-trust** (achieved at `65bfe3f`) from **CI runner immutable action-SHA pinning**.

---

## 4. BibTeX / Citation-F1 Cross-Check

### 4.1 Current Bibliography Status
- `vol4-builds-web/p16-zero-drift-web-portal/literature/` currently contains **ZERO `.bib` files** (`dossier.md` was generated directly from primary codebase forensics without a `.bib` file).
- To meet top-tier conference/journal standards (SIGGRAPH / WWW / CHI / IEEE Vis / ICRA Systems), Paper 16 MUST ground its four technical pillars — **(1) quantized 3D mesh compression & technical CAD hidden-line rendering, (2) RFC 1952 deterministic gzip streaming & quaternion interpolation, (3) hash-strict Content Security Policy (`script-src 'sha256-...'`), and (4) WCAG 2.1 perceptual contrast/motion accessibility & MCP simulation benchmarks** — in canonical peer-reviewed literature and W3C/IETF/Khronos standards.

### 4.2 Complete Web-Verified Canonical BibTeX Suite for Paper 16 (`ZERO` Fabricated Refs)
Every entry below was individually verified via `search_web` against ACM Digital Library, IEEE Xplore, AIAA, IETF RFC Editor, W3C, and Khronos specifications:

```bibtex
@inproceedings{deering1995geometry,
  author    = {Deering, Michael},
  title     = {Geometry Compression},
  booktitle = {Proceedings of the 22nd Annual Conference on Computer Graphics and Interactive Techniques (SIGGRAPH '95)},
  pages     = {13--20},
  year      = {1995},
  publisher = {ACM},
  doi       = {10.1145/218380.218391}
}

@misc{khronos2020meshquant,
  author       = {{Khronos 3D Formats Working Group}},
  title        = {{KHR\_mesh\_quantization}: {glTF} 2.0 Extension Specification},
  year         = {2020},
  howpublished = {\url{https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_mesh_quantization}},
  note         = {Khronos Group Ratified Extension; contrasts zero-decoder-WASM integer grid quantization against Draco bitstream coding}
}

@inproceedings{saito1990comprehensible,
  author    = {Saito, Takafumi and Takahashi, Tokiichiro},
  title     = {Comprehensible Rendering of 3-{D} Shapes},
  booktitle = {Proceedings of the 17th Annual Conference on Computer Graphics and Interactive Techniques (SIGGRAPH '90)},
  series    = {ACM SIGGRAPH Computer Graphics},
  volume    = {24},
  number    = {4},
  pages     = {197--206},
  year      = {1990},
  publisher = {ACM},
  doi       = {10.1145/97880.97901}
}

@techreport{deutsch1996gzip,
  author      = {Deutsch, L. Peter},
  title       = {{GZIP} File Format Specification Version 4.3},
  institution = {Internet Engineering Task Force (IETF)},
  type        = {RFC},
  number      = {1952},
  year        = {1996},
  month       = may,
  doi         = {10.17487/RFC1952},
  url         = {https://www.rfc-editor.org/rfc/rfc1952}
}

@article{shepperd1978quaternion,
  author  = {Shepperd, Stanley W.},
  title   = {Quaternion from Rotation Matrix},
  journal = {Journal of Guidance and Control},
  volume  = {1},
  number  = {3},
  pages   = {223--224},
  year    = {1978},
  doi     = {10.2514/3.55767b}
}

@inproceedings{weichselbaum2016csp,
  author    = {Weichselbaum, Lukas and Spagnuolo, Michele and Lekies, Sebastian and Janc, Artur},
  title     = {{CSP} Is Dead, Long Live {CSP}! {O}n the Insecurity of Whitelists and the Future of {C}ontent {S}ecurity {P}olicy},
  booktitle = {Proceedings of the 2016 ACM SIGSAC Conference on Computer and Communications Security (CCS '16)},
  pages     = {1376--1387},
  year      = {2016},
  publisher = {ACM},
  doi       = {10.1145/2976749.2978363}
}

@misc{w3c2018wcag21,
  editor       = {Kirkpatrick, Andrew and O~Connor, Joshue and Campbell, Alastair and Cooper, Michael},
  title        = {Web Content Accessibility Guidelines ({WCAG}) 2.1},
  year         = {2018},
  howpublished = {W3C Recommendation, \url{https://www.w3.org/TR/WCAG21/}},
  note         = {Success Criteria 1.4.3 (Contrast Minimum), 1.4.11 (Non-text Contrast), 2.2.2 (Pause, Stop, Hide), and 2.3.3 (Animation from Interactions)}
}

@inproceedings{todorov2012mujoco,
  author    = {Todorov, Emanuel and Erez, Tom and Tassa, Yuval},
  title     = {{MuJoCo}: A Physics Engine for Model-Based Control},
  booktitle = {2012 IEEE/RSJ International Conference on Intelligent Robots and Systems (IROS)},
  pages     = {5026--5033},
  year      = {2012},
  publisher = {IEEE},
  doi       = {10.1109/IROS.2012.6386109}
}

@misc{anthropic2024mcp,
  author       = {{Anthropic}},
  title        = {Model Context Protocol ({MCP}) Specification},
  year         = {2024},
  howpublished = {\url{https://modelcontextprotocol.io/}},
  note         = {Open protocol for tool-use bindings between frontier language models and external execution environments}
}

@inproceedings{cadene2026lerobot,
  author    = {Cadene, Remi and Alibert, Simon and Soare, Alexander and Gallouedec, Quentin and Zouitine, Adil and Palma, Steven and Kooijmans, Pepijn and Aractingi, Michel and Shukor, Mustafa and Aubakirova, Dana and Russotti, Martino and Capuano, Francesco and Caroline, Pascal and Choghari, Jade and Moss, Jess and Wolf, Thomas},
  title     = {{LeRobot}: An Open-Source Library for End-to-End Robot Learning},
  booktitle = {International Conference on Learning Representations (ICLR)},
  year      = {2026},
  url       = {https://arxiv.org/abs/2602.22818}
}
```

---

## 5. Hardware-Honesty & Scope Check

Paper 16 sits at the public-facing interface of the entire Total Kinematics portfolio (`totalkinematics.tech`). Every claim in Paper 16 MUST uphold absolute Hardware Honesty:

1. **Zero Physical Hardware Built Across All Four Displayed Platforms (`tk1`, `hand1`, `glove1`, `dog1`):**
   - **Zero physical parts have been ordered, 3D-printed, machined, wired, flashed, or assembled** for `tk1`, `hand1`, `glove1`, or `dog1`.
   - Every 3D wireframe mesh (`model.bin.gz`), kinematic gait/tendon/linkage animation (`motion.bin.gz`), KineBench manipulation replay (`public/scene/*`), mass, height, BOM cost, and actuator specification rendered on `totalkinematics.tech` is **100% CadQuery parametric CAD, MuJoCo physics simulation, analytical/FEA modeling, and vendor BOM pricing**.
2. **Exact Audit of On-Page vs. Metadata Hardware-Honesty Disclosures at `65bfe3f`:**
   - **Visible On-Page Disclosures (Verified Strong at `65bfe3f`):**
     - `src/components/Mission.astro:3`: Step `tk1` explicitly reads `"Modular humanoid on off-the-shelf actuators (CAD and simulation)."`
     - `src/components/Mission.astro:12-15`: Explicit lede disclosure: *"All models, walks, and benchmark traces shown here are CAD and physics simulations; physical hardware is not yet built."*
     - `src/data/site.ts:18, 20-21, 28, 32, 38, 42, 48, 51-52`: Every single design subtitle appends `"(in design and simulation)"`, and spec keys explicitly qualify `"Height (CAD)"`, `"Mass (CAD)"`, `"Parts (BOM)"`, `"Lets go in (firmware)"` *(note: analytical firmware budget / simulated watchdog target, not physical bench timing!)*, and `"Trot (simulated)"`.
   - **Subtle `<meta name="description">` Nuance to Note Honestly (`src/layouts/Layout.astro:12`):**
     - While visible page copy (`Mission.astro` and `site.ts`) is explicitly qualified as CAD and simulation, `src/layouts/Layout.astro:12` still sets the HTML `<meta name="description">` / `og:description` default to `"Total Kinematics builds modular open-architecture robotics hardware and simulation benchmarks: tk1, hand1, glove1, dog1, and KineBench."` and `site.ts:42` labels `glove1`'s `120 ms` target `"Lets go in (firmware)"` when no physical MCU has been flashed yet. Mentioning both the explicit visible disclosures *and* this `<meta>`/label precision audit item reinforces Paper 16's zero-spin scientific rigor!
3. **Active `glove1` Engineering Hold (`479 MPa` Carriage Stress):**
   - Paper 16 must explicitly state that `glove1` remains under a **mandatory pre-print / powered-wear engineering hold** (`479 MPa` analytical peak bending stress in the `1.5 mm` dorsal carriage wall vs `50 MPa` PETG yield), and that `totalkinematics.tech` intentionally presents `glove1` strictly as `"in design and simulation"` rather than a printable/wearable release.
4. **Exact Test, `skip`, and `xfail` Inventory Across `totalkinematics.tech` (`65bfe3f`):**
   - **`0` `xfail` / `todo` markers** across all Python (`scripts/test_tkmodel.py`, `34` tests), Node (`scripts/csp.test.mjs` `17` tests + `scripts/kinebench.test.mjs` `26` tests = `43` tests), and Playwright (`scripts/checks.mjs`, `23` end-to-end browser/CSP/WebGL/WCAG checks) suites.
   - **Exact conditional `skip` (`1` total across all test files):** `scripts/test_tkmodel.py:379` (`pytest.skip("sibling tk1/robot checkout not present beside ...")`) skips the optional live cross-repo `export_robot.py` integration test *only* when `totalkinematics.tech` is checked out standalone in CI without sibling CAD repos; the 33 standalone `tkmodel` unit/codec/fuzz tests run unconditionally (`0` skips).
   - **Exporter Dependency Boundary:** `scripts/export_{robot,scene,hand1,glove1,dog1}.py` are **offline developer build scripts** executed locally against sibling CadQuery/MuJoCo checkouts to produce the committed `public/<id>/*.{json,bin.gz}` artifacts; the public static build (`astro build`) and CI verification require **zero** CadQuery, OCCT, or MuJoCo runtime dependencies in production.
