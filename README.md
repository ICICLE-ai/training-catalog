<div align="center">

<h1 align="center">ICICLE AI Institute Training Catalog</h1>

**One searchable home for ICICLE component docs, API references, education material and workshops.**

[![Deploy](https://github.com/ICICLE-ai/training-catalog/actions/workflows/deploy.yml/badge.svg?branch=main)](https://github.com/ICICLE-ai/training-catalog/actions/workflows/deploy.yml)
[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)
[![Docusaurus](https://img.shields.io/badge/Docusaurus-3.8-3ECC5F?logo=docusaurus&logoColor=white)](https://docusaurus.io)
[![Site](https://img.shields.io/badge/site-live-0A7BBB?logo=githubpages&logoColor=white)](https://icicle-ai.github.io/training-catalog/)
[![AGENTS.md](https://img.shields.io/badge/agents-AGENTS.md-black)](AGENTS.md)
[![DOI](https://img.shields.io/badge/DOI-10.22369%2Fissn.2153--4136%2F17%2F2%2F7-blue)](https://doi.org/10.22369/issn.2153-4136/17/2/7)

[**Live site**](https://icicle-ai.github.io/training-catalog/) · [Tutorials](#tutorials) · [How-To Guides](#how-to-guides) · [Explanation](#explanation) · [Build your own with DocGen](#create-a-similar-documentation-catalog) · [Citation](#citation)

</div>

The Training Catalog collects the documentation of every ICICLE component in one place. Pages are generated from each component's GitHub README, tagged by research thrust and release, and published to GitHub Pages on every merge to `main`.

> [!TIP]
> **Want a catalog like this for your own organization?** Try [**DocGen**](https://github.com/ICICLE-ai/DocGen) with your AI coding agent: Claude Code, Cursor, Gemini CLI, Codex and others.

**Tags:** Software

### License

[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](https://www.gnu.org/licenses/gpl-3.0)

Licensed under the GNU General Public License v3.0. See [LICENSE](LICENSE).

## References

- [Live Training Catalog](https://icicle-ai.github.io/training-catalog/)
- [DocGen](https://github.com/ICICLE-ai/DocGen): build a documentation catalog from your own repos with AI agents
- [Docusaurus](https://docusaurus.io/) and the [Diátaxis](https://diataxis.fr/) documentation framework
- [AGENTS.md](AGENTS.md): repo guide and skills for AI coding agents
- [RELEASE_PROCESS.md](RELEASE_PROCESS.md): how an ICICLE release flows into the catalog

### Citation

The design of this catalog is described in the paper below. If you use the Training Catalog, please cite it (also available from GitHub's **Cite this repository** button, via [`CITATION.cff`](CITATION.cff)):

> Amit Vyas, Carlos Guzman, Neelima Savardekar, Mary Thomas, Michelle Miller, Alfonzo Morales, Joe Stubbs, Christian Garcia, and Beth Plale. 2026. **A Documentation Catalog for the AI Ecosystem: Design of the ICICLE AI Training Catalog.** *Journal of Computational Science Education* 17, 2 (November 2026), 39–45. [https://doi.org/10.22369/issn.2153-4136/17/2/7](https://doi.org/10.22369/issn.2153-4136/17/2/7)

<details>
<summary><b>BibTeX</b></summary>

```bibtex
@article{vyas2026documentation,
  title   = {A Documentation Catalog for the {AI} Ecosystem: Design of the {ICICLE} {AI} Training Catalog},
  author  = {Vyas, Amit and Guzman, Carlos and Savardekar, Neelima and Thomas, Mary and Miller, Michelle and Morales, Alfonzo and Stubbs, Joe and Garcia, Christian and Plale, Beth},
  journal = {Journal of Computational Science Education},
  volume  = {17},
  number  = {2},
  pages   = {39--45},
  year    = {2026},
  month   = nov,
  doi     = {10.22369/issn.2153-4136/17/2/7}
}
```

</details>

## Acknowledgements

*National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606)*

## Issue reporting

Please report problems or suggestions via [GitHub Issues](https://github.com/ICICLE-ai/training-catalog/issues). Include the page URL and what you expected to see.

---

# Tutorials

## Run the catalog locally

**Prerequisites:** Node.js 18+ and npm.

```bash
git clone https://github.com/ICICLE-ai/training-catalog.git
cd training-catalog/my-website
npm install
npm run start        # dev server at http://localhost:3000/training-catalog/
```

A production build needs the analytics variables; any placeholder values work locally:

```bash
UMAMI_WEBSITE_ID=local UMAMI_ANALYTICS_DOMAIN=example.com UMAMI_DATA_HOST_URL=https://example.com npm run build
npm run serve
```

---

# How-To Guides

## Add or update a component

1. Create a branch from `main`.
2. Ask your AI agent to run the matching skill from [`.claude/skills/`](.claude/skills/): `icicle-tc-deploy-doc` for docs, `icicle-tc-deploy-api` for OpenAPI docs, `icicle-tc-deploy-resource` for resource links, or `icicle-release` for a full release from the release CSV.
3. Check that `npm run build` passes, then open a pull request to `main`. The **PR build check** must pass before it can merge, and merging deploys the site automatically.

## Mark a release

After a release PR is merged and deployed, go to **Actions → Release tag → Run workflow** and enter the version, e.g. `v2026.12.0` (`vYYYY.MM.N`: release month, then `0`, `1`, … for later fixes that month). It tags the tip of `main` and publishes a GitHub Release with the merged PRs listed.

## Create a similar documentation catalog

[DocGen](https://github.com/ICICLE-ai/DocGen) turns the READMEs across your public repos into a structured, searchable Docusaurus catalog like this one. Open it with Claude Code, Cursor, Gemini CLI, Codex or another AI coding agent and follow its README.

---

# Explanation

## How it works

```
component README ──► parser (skills) ──► my-website/docs/ ──► Docusaurus build ──► GitHub Pages
```

- **Source of truth:** each component's own GitHub README. The catalog never hand-edits component content; re-running the parser refreshes pages and keeps tags additive.
- **Branches:** `main` is the default, protected branch (changes arrive by pull request) and the only one that deploys. `docusaurus-demo` is a frozen, read-only copy of the old deploy branch, and the pre-2026-12 `main` is kept at tag `archive/main-2025-09`.
- **For AI crawlers:** every build also publishes `llms.txt` and `llms-full.txt`.
