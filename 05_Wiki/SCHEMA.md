# Wiki Schema

## Domain
İkinci beyin (personal knowledge management) + makina mühendisliği/elektrik-elektronik mühendisliği + mekanik tesisat hesapları + yazılım geliştirme.

## Conventions
- Wiki klasörü: `05_Wiki/` (raw/, entities/, concepts/, comparisons/, queries/, _archive/)
- File names: lowercase, hyphens, no spaces (e.g., `transformer-architecture.md`)
- Every wiki page starts with YAML frontmatter
- Use `[[wikilinks]]` to link between pages (minimum 2 outbound links per page)
- When updating a page, always bump the `updated` date
- Every new page must be added to `index.md` under the correct section
- Every action must be appended to `log.md`

## Tag Taxonomy
- Models: model, architecture, benchmark, training
- People/Orgs: person, company, lab, open-source
- Techniques: optimization, fine-tuning, inference, alignment, data
- Engineering: mekanik, tesisat, hesap, standart, malzeme
- Software: python, git, devops, api, webhook
- Meta: comparison, timeline, controversy, prediction, note

## Page Thresholds
- Create a page when an entity/concept appears in 2+ sources OR is central to one source
- Add to existing page when a source mentions something already covered
- Don't create a page for passing mentions
- Split a page when it exceeds ~200 lines

## Update Policy
When new information conflicts with existing content:
1. Check the dates — newer sources generally supersede older ones
2. If genuinely contradictory, note both positions with dates and sources
3. Flag for user review in the lint report
