# Provence, nonstop.

Website by Reperio Studio about United's nonstop flight from Newark to Marseille Provence (MRS).

- `src/page.html` is the working copy of the whole site in one file.
- `build/build.py` turns it into one page per address in `site/`.
- `site/` is the folder to publish. Images are in `site/img`, PDFs in `site/docs`.

## Build

```
BASE=https://www.your-domain.com python3 build/build.py
```

Requires Python 3 with Playwright and Chromium. Until the real domain is connected, build with the temporary address and keep search engines out:

```
BASE=https://provence-nonstop.louis-40b.workers.dev NOINDEX=1 python3 build/build.py
```

## Hosting (Cloudflare Pages)

- Build command: none
- Build output directory: `site`
