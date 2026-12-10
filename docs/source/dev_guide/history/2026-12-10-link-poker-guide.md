---
myst:
  html_meta:
    description: "The README and the documentation link to the interactive poker guide on GitHub Pages with prominent call-to-action cards."
---

# Linking the interactive poker guide

| | |
|---|---|
| **Date** | 2026-12-10 |
| **PR / Issues** | #118 |
| **Version** | Unreleased |
| **Breaking** | No |

## Summary

The interactive poker guide, published with GitHub Pages in
{doc}`2026-12-10-github-pages`, is now linked from three places where people
start: the README, the main page of the documentation and the Poker Fundamentals page.
Each place has a prominent call to action rather than a plain link, so readers who are
new to poker find the guide before they read the rules as text. No code changed.

## Details

### Changes

- `README.md`: a green "Learn Poker" badge next to the documentation badges, and a "New
  to Poker?" box under the Coding Agents box, with a large button to the guide.
- `docs/source/index.rst`: the guide is added to the "Useful links" line, and a card
  with a button sits between the introduction and the feature list.
- `docs/source/poker_fundamentals.md`: the same card, worded for readers who prefer to
  learn by watching, right after the introduction.
- `docs/source/_static/css/custom.css`: the `poker-guide-cta` styles shared by both
  cards. They use the guide's own felt green and chip gold, so the card looks the same
  in the light and dark themes and is clearly tied to the guide.

### Design decisions and alternatives considered

- **Raw HTML cards instead of an admonition.** An admonition looks like every other note
  on the page and does not stand out. The card is a few lines of HTML with one shared
  stylesheet, and both pages use the same markup.
- **Placed near the top.** On both pages the card comes right after the introduction,
  so readers see it without scrolling.
