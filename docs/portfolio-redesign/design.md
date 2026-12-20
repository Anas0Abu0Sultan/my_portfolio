# Academic and engineering portfolio redesign

The user's attached brief authorizes direct implementation of a substantial redesign. The chosen direction is restrained dark editorial design: compact natural headings, a level portrait, three-column work grid, full-width experience list, a dedicated publication card, compact education, grouped skills and a concise contact section. Use the exact supplied palette and a 4/8px spacing scale. Existing Django records and URL names remain authoritative.

## Audit

- The previous public page uses 85px section padding, two-column section labels that leave an empty experience column, oversized cards, numbered labels and a mock terminal portrait. The public base is separate from legacy form pages.
- Existing management/auth templates contain repeated inline light CSS, multiple Bootstrap/CDN versions, legacy tourism metadata and invalid nested body tags. They need one shared form layout and reusable field rendering.
- Homepage queries are fixed to the portfolio owner (user 2). The local snapshot contains 3 projects, one education record, one training role and one research role. The public remote portfolio has additional roles and projects; do not import or overwrite production records automatically.
- Local CV files date to 2024. Personal and education descriptions still say undergraduate. Local GPA is 3.60, while the later publicly linked CV reports an 89.16% average. Avoid converting or reconciling GPA scales without a transcript.
- Experience.link currently points to screenshot-hosted certificates, not the publication. The primary paper establishes the title, authors, journal, September 2023 publication, neural-network methodology and a reported 99.57% result on its specific dataset. It does not establish clinical validity.
- Contact currently accepts unvalidated POST input, has no failure feedback and renders an incomplete home on GET. Preserve the form fields, CSRF, email recipient and mail delivery path while adding Django validation, bound error redisplay and delivery-failure feedback. Never send real mail during verification.
- Project detail descriptions/media are available but structured implementation/features and repository fields do not exist. Derive only supported technology tags and readable description paragraphs; do not invent metrics, repositories or demos.
- Existing media, migration history, database and dormant legacy templates must remain intact. No runtime dependency additions.

## Content handling

Keep ORM data dynamic. Presentation helpers group skills, separate research from work and remove superseded student-status wording without saving records. Newly verified publication metadata and supplemental CV evidence live in a source-labelled JSON catalog; it does not duplicate projects, roles or contact details. Academic average may be shown with its linked CV source, but exact honours translation and top-10% distinction remain unpublished pending official records. Do not silently replace the locally uploaded CV with an external version. Preserve the existing CV download and document that it needs updating.

## Delivery

Reuse the existing application, add reusable card/form partials, use local CSS/JS and optional self-hosted font subsets. Serve optimized derived image previews alongside originals. Implement all public, management and auth templates consistently. Add tests for actual content transforms, mixed research records and contact validation/failure paths. Run the application and browser checks at 360, 390, 768, 1024 and 1440 pixels when tooling is available; capture before/after screenshots and page heights. Do not deploy, push or publish.
