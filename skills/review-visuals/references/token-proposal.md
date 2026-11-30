# Token proposal

Read this file only when the user asks for token definitions or a proposal
page, or explicitly chooses that deliverable. An audit that ends with findings
does not need it. Run the commands below from the `review-visuals` skill
directory.

The page presents the applicable Color, Typography, Spacing, Layout, and
Radius foundations in one self-contained HTML file.

## Evidence gates

Normalizing an existing system (`"mode": "normalize"`, the
default): inspect the project's source tokens, CSS or theme values, computed
styles, representative content, and rendered viewports before filling numeric
proposals. If that evidence is unavailable, stop numeric design work, request
or locate it, and provide only a name-and-role scaffold with values marked
`unknown`. Do not invent a convenient scale merely to complete the page.

New system (`"mode": "new-system"`): when the user asks for a new system and
the project has no tokens for the scope, a value may be a design hypothesis.
Mark it `"basis": "hypothesis"` with a `rationale` tied to the stated
requirements, content, brand, or platform. Keep values the project already
supplied, such as an approved brand color, as observed with evidence. The
validator rejects hypotheses in normalize mode and hypotheses without a
rationale. Render the proposal and run its checks before reporting any result
as measured.

Guided proposals (`"approach": "guided"`) record the user's answers in
`preferences` and link each value they shaped with `based_on`. An exact value
from an answer is observed, with the answer as its evidence; a value chosen
from a direction is a design hypothesis. Follow
[token-questions.md](token-questions.md) for the questions and the mapping.

The `basis` labels and license states are separate from the four evidence
states (`observed`, `measured`, `inferred`, `unknown`) that reviews report.
`basis: observed` stands for `observed` or `measured` project evidence or a
recorded user answer. `basis: hypothesis` is a design choice, not evidence, so
anything a review reports about it stays `unknown` until a rendering or check
gives it `observed` or `measured`. A license's `observed`, `inferred`, or
`unknown` keeps its shared meaning, and a license has no `measured` state.
Contrast the validator computes is `measured` for the proposal, not for the
product.

## Decide the tokens

1. Inventory current names, raw values, usage frequency, responsive mappings,
   aliases, and exceptions before proposing a scale.
2. Extend the project's naming convention when one exists. Otherwise propose a
   consistent namespace and show its parts, for example category and step for
   primitives and category and role for semantic tokens.
3. Propose primitive tokens as single reusable values without component
   meaning. Do not give a primitive per-breakpoint values.
4. Propose semantic tokens by role, such as text primary, content gap, section
   gap, container padding, page title, card corner, or pill corner. Map each
   semantic token to primitives per context: `default`, a breakpoint, a
   language, or a theme such as `light` and `dark`.
5. Record current-to-proposed mappings, merged and renamed aliases, deletions,
   retained exceptions, rationale, evidence, and adoption status. Label
   unverified recommendations as `proposed` or `unknown`, never as existing
   standards.
6. In normalize mode, derive values by clustering the project's current system
   and testing the rendered result. In new-system mode, derive each hypothesis
   from the stated requirements, content, and platform, then render and test
   it. Do not copy another design system's numbers, token names, or branding
   unless the project explicitly adopts that system.
7. For color, keep status, data, and validation colors separate from accents
   and declare the background each text or status color must meet, with the
   required contrast ratio. Write color values as hex, `rgb()`, `rgba()`, or
   `oklch()`. Use the project's notation when one exists, otherwise the
   notation the user gave, otherwise hex. The validator computes contrast for
   all four; it composites translucent text over its background, leaves
   contrast against a translucent background unknown, and uses the
   sRGB-mapped color for an `oklch()` value outside sRGB. Other notations,
   such as `hsl()` or color names, get no contrast check.
8. For typography, propose letter spacing and line height separately for the
   actual font, fallback, script, language, size, weight, and role. Do not
   extrapolate one font's values across unrelated roles.

## Typeface specimen posters

When the proposal names typefaces, add an optional `typeface_specimens` array.
The Typography section then opens with one poster card per typeface, above the
type tables. A card is a preview of the proposal, so it uses only the
proposal's own tokens:

- `poster_surface` binds the card to color tokens in the same JSON:
  `background` and `foreground`, and optionally `muted`, `border`, `display`
  for the large glyph, and `radius` for a radius token. Semantic colors
  resolve in their light (or default) mapping; bind a primitive for a fixed
  surface.
- `light_surface` and `light_text`, and `dark_surface` and `dark_text`, draw
  regular and bold "Aa" pills on each surface. Give a pair only when the
  proposal defines that theme; leave the dark pair out when the dark theme is
  undecided rather than inventing one.
- The validator requires 4.5:1 for every text pair and 3:1 for the display
  glyph, and fails a pair whose contrast cannot be computed.
- `headline_specimen` and `body_specimen` are the product's own copy, or
  `{"from": "<typography primitive>"}` to reuse a primitive's specimen. Generic
  typography slogans are rejected.
- A Latin family shown on a Korean or Japanese page, or with Hangul, kana, or
  kanji in its specimens, needs a `cjk_fallback` such as `Noto Sans KR` or
  `Noto Sans JP`, or `scripts` that list what the family itself covers. A CSS
  keyword such as `system-ui` is exempt.
- `license` records a `name` and an `evidence_state` (`observed`, `inferred`,
  or `unknown`). An observed license needs evidence. An unknown license needs
  an open decision that names the family, so hosting and licensing are
  settled before adoption.

The card shows the family, its role badge and token, a large glyph sample
(`Aa`, `Aa 가`, or `Aa あ`), the alphabet, numerals, `Il1O0` with tabular
figures, the headline and body copy, the surface pills, and the designer,
weights, delivery, and license. It does not draw tonal ramps behind small
labels. The renderer adds cards only when `typeface_specimens` is present; it
does not invent them from the type tables.

## Font delivery

`delivery` is `system`, `local` (self-hosted), or `google-fonts`. The page
makes no network requests unless a typeface uses `google-fonts`.

- Use `google-fonts` only for a family you have confirmed that Google Fonts
  serves. A check on 2026-11-30 found Inter, Geist, Geist Mono, Cal Sans,
  Plus Jakarta Sans, IBM Plex Sans, Noto Sans KR, and Noto Sans JP served, and
  Satoshi, Berkeley Mono, and PP Neue Montreal not served. Catalogs change;
  confirm again before relying on that list.
- Confirmation comes from the Google Fonts catalog or from the user, such as
  a stylesheet URL they already use. The bundled scripts are network-free and
  cannot confirm it. When you cannot confirm that Google Fonts serves a family,
  or it does not, write no `fonts.googleapis.com` URL for it: use `local` or
  `system` delivery, record the license `unknown` until it is verified, and add
  an open decision that names the family for hosting and licensing.
- `google_fonts_url` must start with `https://fonts.googleapis.com/css2?` and
  may use only `family` (repeatable) and `display=swap`. The validator refuses
  `text=`, which would send the page's own text to Google, as well as other
  parameters, percent-encoding, and any family the specimen does not declare.
- The rendered page then loads only that stylesheet and preconnects to
  `fonts.googleapis.com` and `fonts.gstatic.com`. Opening it sends the
  viewer's IP address and the font request to Google; the page says so above
  the cards.
- Self-hosted and system fonts show only on a device that has them; otherwise
  the card falls back to the next font in its stack. Check the rendered card
  on the platforms the product targets before reporting how a face looks.

## Build the page

Prefer the data path, which keeps the page consistent and checkable:

1. Write the proposal as JSON matching
   [assets/token-proposal.schema.json](../assets/token-proposal.schema.json).
   [assets/token-proposal-example.json](../assets/token-proposal-example.json)
   shows a normalize proposal: evidence for each value, unknown values,
   changes, and two self-hosted typeface specimens, each paired with a CJK
   fallback, one with its license left `unknown` as an open decision.
   [assets/token-proposal-new-system-example.json](../assets/token-proposal-new-system-example.json)
   shows design hypotheses in a new-system proposal with a system-font
   specimen, and
   [assets/token-proposal-guided-example.json](../assets/token-proposal-guided-example.json)
   shows a guided proposal with recorded answers. No bundled example uses
   `google-fonts` delivery, because opening its page would request fonts from
   Google; a proposal that opts in follows [Font delivery](#font-delivery).
   Set `language` to the reader's language (`en`, `ko`, or `ja` chrome is
   bundled) and write titles, roles, and notes in that language.
2. Validate it. The validator rejects observed values without evidence,
   hypotheses without a rationale or outside new-system mode, references to
   undefined primitives, CSS values that could inject rules or load resources,
   computable contrast below the declared minimum, and specimen posters with
   low contrast, placeholder copy, a missing CJK fallback, or an unsafe font
   URL:

   ```bash
   python scripts/validate_token_proposal.py proposal.json
   ```

3. Render the page from the validated JSON. The renderer reuses the
   template's stylesheet and localized chrome, omits foundations that are not
   in scope, and refuses invalid input:

   ```bash
   python scripts/render_token_proposal.py proposal.json --output design-token-proposal.html
   ```

4. Open the page at a wide viewport and at about 375 CSS px. Confirm that
   previews draw the proposed values, each color row shows a swatch and lists
   its hex, `rgb()`, and `oklch()` notations, unknown values show the unknown
   marker, design hypotheses start with "Newly chosen" (새로 정한 값,
   新たに決めた値), the page does not scroll
   horizontally, and tables scroll only inside their own regions. Fix the
   data, not the generated markup, then render again.
5. Check the final file and report the output path, unknown values, design
   hypotheses, and open decisions:

   ```bash
   python scripts/validate_token_proposal.py proposal.json --html design-token-proposal.html
   ```

Without Python, copy
[assets/token-proposal-template.html](../assets/token-proposal-template.html),
replace or explicitly resolve every placeholder, duplicate rows, ramp steps,
and frames as needed, delete out-of-scope sections from both the page and its
navigation, and state that the deterministic checks were not run.

The page must keep: the status badge and `data-proposal-status="proposed"`;
previews drawn from the proposed values (color ramps and pairs, type
specimens, spacing bars, radius corners, container frames); one column per
mapping context; the unknown marker instead of guessed values; the
"Newly chosen" prefix on design hypotheses; the changes and
decisions sections; semantic headings, table captions, keyboard-scrollable
table regions, visible focus, reflow, reduced-motion behavior, and print
readability; and no network requests other than the Google Fonts stylesheets
of typefaces that opt into them. A hand-filled page stays fully offline: the
validator allows those links only when it checks the page together with its
proposal JSON. The template's own chrome follows the default budget in
`SKILL.md`; do not add decorative gradients, glows, or shadows to it. Specimen
posters take their colors and radius from the proposal, not from the chrome.

When the user requested the files, write them where the user asked, or to an
established project documentation or artifact directory; otherwise write
`design-token-proposal.html` to the project root and report the path. The
artifact is a review proposal, not evidence that the project has adopted the
tokens.
