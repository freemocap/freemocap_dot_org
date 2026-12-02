# Publications list (About Us > Validation)

The paper lists on the About Us page are generated from one file:
`httpdocs/dist/freemocap-publications.bib`. That same file is what people download
(freemocap.org/freemocap-publications.bib), so the page and the download can't drift apart.

## Add a paper

1. Add an entry to the `.bib`. Copy a nearby one. Every shown paper needs a `url`.
2. Give it tags in `keywords`: exactly one kind tag, plus any area tags.
   - `validation`: compared FreeMoCap with a reference system and reported agreement. Goes under **Validation**.
   - `uses`: used FreeMoCap to collect or process its data. Goes under **Research using FreeMoCap**.
   - `mentions`: only names or cites FreeMoCap. Goes under **Mention FreeMoCap** as a plain list.
   - `software`: the FreeMoCap citation itself (feeds the "Cite FreeMoCap" popup under the Validation title).
   - `featured`: on one `validation` entry, gives it the wide bar at the top.
   - Area tags: gait, balance, prosthetics, clinical, biomechanics, neuroscience, animation, language, robotics, design, data. Add new ones to `AREAS` in `build-publications.mjs`.
   - `annote`: one sentence on what the paper does with FreeMoCap. It goes in the downloaded file, not on the page.
3. Run `node tools/build-publications.mjs`. It rewrites the three blocks marked `publications:toolbar`, `publications:validation` and `publications:research` in `about-us.html` (the hand-written "Documentation and data" links sit between them and are left alone) and stops with a message if a tag is missing or unknown.
4. Commit both files.

`node tools/build-publications.mjs --check` exits 1 if the page doesn't match the `.bib`.

The Format chip (Journal, Conference, Thesis, Preprint, Book chapter) comes from the BibTeX entry type, so there is nothing to tag.
Entries are shown in file order within each group.
