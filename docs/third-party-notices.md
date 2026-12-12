# Third-party notices

FORGE is an independent project built to run on OpenCode. It is not
affiliated with or endorsed by the OpenCode project or its maintainers.

- OpenCode is a separate third-party application with its own license.
  FORGE does not bundle OpenCode, its binaries, or its source code.
- FORGE does not bundle model weights, inference engines, or provider SDKs.
- The FORGE logo and documentation are original works of Ivwananji
  Technologies and are licensed under the repository's MIT license.

If a future release incorporates third-party code, its license and
attribution will be listed here before redistribution.

## Vendored components (codebase intelligence, 2026-12-12)

- **Floorplan** (MIT, © 2026 Hayden Smith) — `skills/floorplan/scripts/`
  and `assets/` vendored byte-exact at commit
  `94f81b463b7617e06d873ac71323ce71644c8399` (v0.11.0) under
  `tools/floorplan-vendor/`; license text in `tools/floorplan-vendor/LICENSE`,
  per-file SHA-256 in `FORGE-PROVENANCE.json`, upstream fingerprint in
  `tools/floorplan-vendor/CHECKSUMS.txt`. Upstream:
  https://github.com/haydenschmitty/floorplan
- **ELK (elk.bundled.js)** — bundled inside Floorplan's viewer assets;
  see `tools/floorplan-vendor/assets/vendor/elkjs-LICENSE.md`
  (Eclipse Public License 2.0 / GPL+CE dual; bundled as-is upstream).
- **Inter / JetBrains Mono fonts** — bundled inside Floorplan's viewer
  assets; see the `*-LICENSE.txt` files under
  `tools/floorplan-vendor/assets/vendor/fonts/` (SIL Open Font License).
