# Implementation plan

Spec: `design.md`. Execute in the current checkout to preserve the IDE's uncommitted state. No production data writes or remote publishing.

- [x] Capture baseline desktop/mobile screenshots and height before changing public UI.
- [x] Add tests for data presentation, publication separation, missing optional media, contact validation and email failure feedback. Confirm failure before implementation.
- [x] Add source-backed publication metadata and pure presentation helpers; keep records and URLs compatible.
- [x] Introduce the supplied visual tokens, compact responsive layout, shared form fields and consistent auth/management layouts.
- [x] Update home and project details. Keep conditional owner tools, CV, original images and project URLs.
- [x] Add optional image previews and fonts without runtime dependencies or blocking third-party assets.
- [x] Verify Django and browser behavior, responsive sizes, anchors, keyboard/mobile navigation, contact requests with email mocked, and CV/media responses. Capture final screenshots and actual height reduction.
- [x] Independent code review; resolve substantive findings and record remaining verification needs.

Review complete: supporting document/owner actions were restored, accessible errors and near-form contact success were verified, and stale active navigation after scrolling to the top was fixed. All final browser checks pass.
