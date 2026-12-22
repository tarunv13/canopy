# Jobs4Conservation: design file

## Brief

- **Subject:** Jobs4Conservation, an AI for social good initiative: a free, open-source weekly job and PhD radar
  for wildlife, conservation and environment careers. Built in India.
- **Audience:** early-career ecologists and conservationists (students, field staff, researchers), many outside
  the Global North; second audience: people who forward openings (lab managers, mentors, cohort leads).
- **Job of the site:** in 3 seconds, show that this is not another job board but a filter over the scattered
  digests people already get; then send them to the demo and to "Use this template".
- **Constraints:** static GitHub Pages site (`docs/`), no build step, no third-party requests, no em or en dashes,
  plain words, honest claims (no invented users, stars or testimonials), AA contrast, works without JS.
- **Stack:** plain HTML, CSS and one small script, because the site is an existing static Pages folder with no
  build step; GSAP core is vendored for the one signature sequence. No Lenis (native scroll suits a tool page),
  no WebGL (the brief is a product page, so the craft goes into type, layout and one moment).

## Concepts considered

| Territory | Idea | Signature | Anchor | Orig | Fit | Feas | Portable (low good) |
| :--- | :--- | :--- | :--- | :-: | :-: | :-: | :-: |
| Profession's material | **The digest, sifted.** The hero is a real-shaped mailing-list digest; the radar reads it line by line | Lines that are courses or volunteer spots are struck out, posts that fail a gate get an ochre stamp, the survivors rise into a ranked list with scores | The 22 Dec 2026 ECOLOG-L digest: 16 posts, 2 courses, 3 volunteer or teaching placements | 4 | 5 | 5 | 1 |
| Place | Pugmark trail: posts as tracks across a map, the radar follows the trail | Tracks converge into one path | Ranthambhore field craft | 4 | 3 | 3 | 3 |
| Formal system | Radar sweep with blips | A sweep lights up posts | the word "radar" | 2 | 3 | 5 | 5 |

**Chosen: the digest, sifted.** It shows the linkage problem and the product in one moving frame, and it
could not belong to any other tool.

## Concept card

```
Idea:        Your inbox already holds the jobs; Jobs4Conservation sifts the digest for you.
Metaphor:    a mailing-list digest read with a pencil: strike, stamp, keep.
Signature:   the hero digest sifts itself: strike-through on non-roles, ochre gate stamps,
             survivors slide up into one list, each tagged with where it came from (GSAP timeline, one clock).
Emotion:     relief: the noise falls away and four lines remain.
Motion verb: "sift": lines slide and settle like sorted paper; strikes draw left to right.
Screenshot:  the half-sifted digest: struck lines, one ochre "citizens only" stamp, a kept line from YETI.
```

## Art direction

- **Palette:** Paper `#F3F1EA` (ground), Bark `#17211B` (ink), Lichen `#59665D` (muted, 5.6:1 on Paper),
  Rule `#D6D9CE` (line), Canopy `#2D6A45` (accent, 6.2:1 on Paper), Ochre `#7F4A00` (gate stamps, AA on its tint),
  Night `#17211B` with Paper text (curtain and footer).
- **Type:** Bricolage Grotesque (display, 600 to 800, optical size) for headings and the wordmark; Atkinson
  Hyperlegible (body, 400 and 700), chosen for low-vision readers; IBM Plex Mono (400, 500) for the digest,
  labels and scores. All self-hosted from Google Fonts files.
- **Scale:** fluid; display `clamp(44px, 8.2vw, 124px)` tracking -0.035em leading 0.92; h2 `clamp(28px, 3.6vw, 48px)`
  tracking -0.02em; body 18px / 1.55; mono labels 13 to 14px tracking 0.02em.
- **Grid:** 12 columns, 24px gutter, max 1240px, outer margin `clamp(20px, 5vw, 64px)`. Headings hang on column 1;
  body text never wider than 7 columns.
- **Shape:** radius 2px everywhere (paper and pencil, not pills). Rules are 1px Rule lines.
- **Motion:** one ease `cubic-bezier(.2,.7,.1,1)` (`power3.out` in GSAP); small things 260ms, lines 520ms,
  the sift sequence about 3.4s. Hover on primary links and buttons: underline draws left to right and the
  arrow slides 4px ("sift"). Idle: a thin reading cursor moves down the digest every few seconds and re-sifts
  one line. Reduced motion: the digest renders already sifted, no idle.
- **Logo:** the mark is a digest of four lines in a 2px-radius square; the top line is Canopy and longer, the
  other three are Rule-grey and struck. Wordmark: "Jobs4" in Canopy, "Conservation" in Bark, Bricolage 800.

### Composition plan

```
HERO (split, 5/7)            HOW (index list)              PROOF (big number + quote rail)
| Jobs4        | digest   |  | 1 Read ......... boards  |  | 43.90%   | three sourced facts |
| Conservation | sifting  |  | 2 Gate ......... visa    |  |  paid in |  in a rail          |
| lede, 2 CTAs | 16 lines |  | 3 Score ........ /100    |  |  field   |                     |
                              | 4 Digest ....... Monday  |
AI ROLE (two-column contrast: rules | Claude)    LIMITS + ASK (full-bleed Night band)
FAQ (details list, left headings)               FOOTER (wordmark, DOI, links)
```

### Genericness test

A generic model would land on a dark hero with a radar sweep and three feature cards. Changed: the hero is a
digest (content as image), the features are an index list with leaders, and the proof is a sourced number,
not a testimonial. Colour avoids acid green on black and cream with terracotta: Paper with Bark, Canopy and an
Ochre used only for gate stamps.

## Still page decision

The page is quiet at rest apart from the digest's reading cursor, which re-sifts one line every few seconds
while the hero is on screen (paused off screen, off under reduced motion).
