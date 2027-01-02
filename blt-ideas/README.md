# BLT Ideas

**Live Site:** [https://ideas.owaspblt.org/](https://ideas.owaspblt.org/)<br>
**Source Code:** [https://git.owaspblt.org/BLT/BLT-Ideas](https://git.owaspblt.org/BLT/BLT-Ideas)

BLT Ideas is a collection of brainstorming proposals for potential future development of [OWASP BLT](https://git.owaspblt.org/BLT/BLT-Core). Each idea is scoped to a standalone 350-hour development slot and represents community-driven direction — not official project commitments.

For the full list of ideas, descriptions, differentiation guide, and hours analysis, visit the deployed Cloudflare Worker.

For detailed written documentation, see [DETAILS.md](DETAILS.md).

## Idea IDs

An idea ID is a letter and a two-digit year: `A-26` is idea A of 2026, `A-27` is idea A of 2027. Letters start again each year, so an ID is never reused. The 2026 ideas were first published without the year, so an older link or discussion that says "Idea A" means `A-26`.

## Adding an idea

1. Take the next free letter for the year and create `Idea-<letter>-27.md` in this folder (not in a subfolder). Check the open pull requests too, in case someone has already taken the letter.
2. Start the file like this. The page reads the title, the one-liner and the repository from it:

   ```markdown
   # Idea A-27 — Short title (350h)

   **One line:** What the idea does, in one sentence.

   **Repository:** OWASP-BLT/BLT-University
   ```

3. Refer to other ideas by full ID ("Idea B-26"). The overlap matrix is built from these mentions.
4. Add a short entry under "2027 ideas" in [DETAILS.md](DETAILS.md).
5. Run `python scripts/generate_page.py` and `python -m unittest discover -s tests`, then open `dist/index.html`.

When a new year opens, change `CURRENT_YEAR` in `scripts/generate_page.py`. Nothing needs renaming.

## Run locally

You need Python 3.9 or later and nothing else. From the repository root:

```sh
cd blt-ideas
python scripts/generate_page.py          # writes dist/index.html
python -m unittest discover -s tests     # runs the tests
python -m http.server -d dist 8000       # then open http://localhost:8000
```

## Cloudflare Workers deployment

The site is served by a Cloudflare Python Worker. Deploy it with:

```sh
npx wrangler deploy
```

Wrangler runs `python scripts/generate_page.py` before each deployment and uploads the generated `dist/` assets. Set `GITHUB_TOKEN` when deploying to include GitHub discussion participants and upvotes.

For a repository connected in the Cloudflare dashboard, set the build command to `python scripts/generate_page.py` and leave the deploy command as `npx wrangler deploy`. Cloudflare hosted Builds does not run Wrangler custom build hooks.
