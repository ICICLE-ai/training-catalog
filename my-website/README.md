# Training Catalog site

This folder is the [Docusaurus](https://docusaurus.io/) site for the ICICLE AI Institute Training Catalog. Run all `npm` commands from here.

```bash
npm install
npm run start   # local dev server
npm run build   # production build (see the root README for the env vars it needs)
```

**Deploying:** don't deploy by hand. Open a pull request to `main`; merging it runs the GitHub Actions workflow that builds and publishes the site to GitHub Pages.

See the [root README](../README.md) for setup and how-to guides, and [AGENTS.md](../AGENTS.md) for the folder layout and skills.
