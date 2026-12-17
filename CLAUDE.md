# Provence, nonstop. Project instructions

Read `EDITORIAL_GUIDELINES.md` before writing or editing any copy on this site. It is the editorial standard for every page, caption, label and call to action.

## Standing rules

- Every mention of the flight states its season: daily, June 4 to October 29, 2027.
- No titles or labels of the form "The + noun". Say what the thing is.
- Say "high-speed train", not the brand name.
- Say "joint venture with Lufthansa, SWISS, Austrian, Brussels Airlines and Air Canada", never "A++".
- New things carry a "Brand new" tag.
- Facts need a source. Leave out what cannot be confirmed and flag it.
- The footer credit is "Publisher: Reperio LLC" and nothing more. No links to Reperio, United or the airport in the footer.

## Travel advisor area (`site/provence-pro`)

- Advisors book in the GDS or their booking portals. No united.com links.
- No Amex Fine Hotels + Resorts, no The Edit by Chase, no United Cruises or miles.
- No hotel names in quiz questions or answers.
- Meet & Greet does not include a car transfer.
- The certification is called "Provence Pro" ("Become a Provence Pro"). Do not use "Specialist".
- The page is generated from a source kept outside this repository. Do not edit `site/provence-pro` by hand. `site/advisors-preview` only redirects to it.
- Its privacy policy and terms of use are in the page footer. Change them only on Louis's instruction.

## Working in this repository

- The main site is built by `build/build.py` from `src/page.html` into `site/`. Cloudflare deploys `main`.
- Several sessions push here. Fetch and rebase on `origin/main` before every commit.
- Do not change URLs, slugs or anchor ids.
