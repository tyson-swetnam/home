# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Personal website for T.L. Swetnam (tysonswetnam.com) - a Zensical static site deployed to GitHub Pages.

## Architecture

- Content in `docs/` (markdown files, assets, blog posts)
- Custom theme overrides in `material/overrides/` extend the base theme — `main.html` renders the global editorial topbar, `home.html` is the landing page, `publications.html` is the publication portfolio page
- Configuration in `zensical.toml` defines navigation, theme palette, markdown extensions, and features
- Global JS in `docs/javascripts/landing.js` (loaded once from `main.html`, subscribes to Material's `document$` so it runs on every instant-nav event; dispatches into per-page inits gated by sentinel DOM elements)
- Editorial design tokens + Material chrome overrides in `docs/stylesheets/extra.css`
- **Note**: Blog functionality is not yet available in Zensical (as of May 2026), so the `/blog/` index is a hand-written listing in `docs/blog/index.md` and posts in `docs/blog/posts/` are served as plain markdown pages without blog-specific features (pagination, archives, post metadata)

## Development Commands

```bash
# Install Python deps
pip install -r requirements.txt

# Serve locally with hot reload
zensical serve

# Build static site (output to ./site)
zensical build
```

## Deployment

GitHub Actions workflow (`.github/workflows/publish-docs.yml`) runs on push to `main`:

1. Builds the Zensical site with Python 3.12
2. Uploads `site/` as the Pages artifact and deploys it

GitHub Pages is configured to use **GitHub Actions** as the source (not "Deploy from a branch").

## Crawler policy and OKF bundle

- `landing/index.html` — the standalone home page (WebGL knowledge graph, light/dark toggle). The publish workflow copies it over `site/index.html` after the build, so `docs/index.md` + `home.html` are no longer served at `/`. Edit project, paper and timeline data in its script. Because it is not a Material page, `navigation.instant` must never swap it in: a capture-phase click handler at the top of `landing.js` forces a full page load for every link to the site root (without it the home page renders unstyled when reached from another page).
- `scripts/gen_llms.py` — run by the publish workflow after the build (`python3 scripts/gen_llms.py site`); writes `site/llms.txt` (outline from the OKF bundle) and `site/llms-full.txt` (text of every page from `docs/`, publications from `ALL_PUBS` in `landing.js`). Never commit generated copies.
- `docs/robots.txt` — fully permissive crawl policy for tysonswetnam.com, explicitly welcoming AI/agentic crawlers; copied verbatim to the site root by the build. Keep it permissive.
- `okf/` (repo root, NOT in `docs/`) — an Open Knowledge Format (OKF) v0.3 bundle (spec: https://github.com/open-knowledge-format/open-knowledge-format/blob/main/SPEC.md): `okf/index.md` is the bundle root, `okf/pages/*.md` hold one concept document per site section, `okf/log.md` records changes. It lives outside `docs/` because Zensical would convert the `.md` files to HTML and strip their YAML frontmatter; instead the publish workflow copies `okf/` into `site/okf` after the build so raw markdown is served at tysonswetnam.com/okf/. When adding or removing a nav section, update the bundle (index, pages, log) to match.

## Configuration Notes

- **Python Version**: CI uses Python 3.12; local development should match
- **Configuration File**: `zensical.toml` uses TOML format (not YAML) — structured under `[project]` scope
- **Theme Variant**: Using `modern` variant (default)
- **Palette**: Light/dark schemes with custom token bridges in `extra.css` — `tls-light` / `default` / `home` light, `tls-dark` / `slate` dark
- **Editorial topbar**: rendered globally from `material/overrides/main.html` via `{% block header %}` (after Material's `md-header` via `super()`); Material's `md-header` and `md-tabs` are hidden by CSS so only the custom topbar shows
- **Markdown Extensions**: Includes PyMdown extensions for admonitions, code highlighting, emoji, tabs, and Mermaid diagrams
- **Navigation Features**: Instant loading, tabs (sticky), tracking, breadcrumbs (`navigation.path`), prev/next (`navigation.footer`), `toc.follow`, `toc.integrate`, search (with suggestions/highlighting)
- **Custom Styling**: `docs/stylesheets/extra.css` for site-wide tokens, typography, and Material chrome overrides
- **Custom JS**: `docs/javascripts/landing.js` loaded via `<script src=>` from `main.html` (Zensical's `extra_javascript` directive doesn't reach the rendered output in this version, same as `extra_css` — both are linked directly from the template)
