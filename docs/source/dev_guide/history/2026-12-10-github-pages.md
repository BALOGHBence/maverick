---
myst:
  html_meta:
    description: "An interactive poker explainer page is served with GitHub Pages from the pages/ folder, deployed by a new workflow."
---

# Serving a poker explainer with GitHub Pages

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #116 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

The repository now hosts "Poker, step by step", an interactive beginner's guide to
No-Limit Texas Hold'em, on GitHub Pages. The page is a single self-contained HTML file
in `pages/index.html`. A new workflow, `.github/workflows/deploy_pages.yml`, publishes
the `pages/` folder whenever it changes on `main`, and can also be run by hand. The
library, its tests and the Sphinx documentation are unchanged.

## Details

### Motivation

The guide teaches the rules of poker to people who are new to the game and points them
to Maverick for simulating it. It needs a public URL, and the repository is the
natural home for it.

### Changes

- `pages/index.html`: the explainer page. It has no build step and no dependencies
  besides a Google Fonts stylesheet.
- `.github/workflows/deploy_pages.yml`: uploads `pages/` as a Pages artifact and deploys
  it with `actions/deploy-pages`. It runs on pushes to `main` that touch `pages/` or the
  workflow itself, and on `workflow_dispatch`.

### Design decisions and alternatives considered

- **Deploy with GitHub Actions rather than from a branch.** Publishing from a branch
  would serve either the repository root or `docs/`, which holds the Sphinx sources
  that Read the Docs builds. A workflow publishes exactly the `pages/` folder and nothing
  else.
- **Deploy from `main` only.** Like the PyPI release, the public page follows the stable
  branch. The job also checks the ref, so a manual run on another branch does nothing.
- **Kept separate from the Sphinx documentation.** The API documentation stays on Read
  the Docs. The page is a standalone teaching aid with its own design, so it is not
  built by Sphinx.

### Follow-ups and known limitations

- GitHub Pages must be enabled once in the repository settings, with "GitHub Actions"
  as the source (Settings → Pages → Build and deployment).
- The first deployment happens when this change reaches `main`.
