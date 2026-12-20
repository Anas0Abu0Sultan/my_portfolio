# Content verification and remaining updates

## Confirmed sources

- Local uploaded CV (`media/cv/Anas_Abu_Sultan_CV.pdf`, 2024): engineering discipline, Django/Python experience, neural-network research, and GitHub/LinkedIn URLs. Other local CV copies were inspected and are also undergraduate-era documents.
- Later CV linked from the public portfolio: https://anasabusultan.pythonanywhere.com/media/cv/Anas_Abu_Sultan_CV_QeTmXYj.pdf — retrieved successfully as a PDF. It confirms an 89.16% academic average, a 2020–2025 BSc in Computer Systems Engineering, and later professional roles. This is a self-reported CV, not an official transcript.
- Primary publication: https://philpapers.org/archive/ABUPMO.pdf — title, authors, journal, September 2023 citation, neural-network/feature-analysis methodology and a reported 99.57% result. The public card explicitly limits this result to the study dataset and does not imply clinical validation.
- User confirmed that the concurrent change of the stored name to `Anas Abusultan` was intentional. That value is preserved, including across form and project pages.

## Awaiting confirmation

| Item | Evidence / current discrepancy | Treatment |
| --- | --- | --- |
| Honours wording | Later CV says “Very Good with Second Honor Degree”; no degree certificate/transcript supplied | Do not translate this automatically to UK “Second Class Honours” |
| Top 10% ranking | Requested in brief; absent from available official records | Not displayed |
| Numeric grade | Later CV reports 89.16%; local database GPA is 3.60 | Show sourced percentage; do not silently convert or overwrite stored GPA |
| Latest employment | Later CV has TechCare from June 2025 “present”; public portfolio gives an end date in January 2026 | Do not invent current status or append a guessed end date |
| Local missing content | Local snapshot lacks later TechCare/freelance records, later projects and the online AI course present on the public portfolio | Keep ORM records dynamic; no automatic remote import or database overwrite |
| Contact details | Local portfolio email differs from the later CV; existing mail recipient is preserved | Confirm preferred contact address and receiving mailbox before sharing |
| Downloadable CV | The current Django CV field still points to the older local upload | Download remains functional; upload the approved current CV through the profile editor |

New publication metadata and source links are maintained in `port_app/content/verified_profile.json`, which covers fields absent from the legacy schema. Existing editable records remain in Django. Changes to this catalog require an application restart because it is cached in memory.
