// Knowledge-base manifest (no dependencies).
//
// When the build runs with KB_MANIFEST=1, writes build/kb-manifest.json: one record
// per published page (docs, API, Education, workshops, resources) with its source
// markdown and the metadata Docusaurus already knows (title, URL, tags, last update).
// kb/ingest.py turns it into overlapping chunks for the vector knowledge base.
//
// The manifest is regenerated from scratch on every build, never committed, and
// not written during a normal deploy build (KB_MANIFEST unset), so it is never
// published with the site. Contributor templates (sample_docs, "Sample APIs") are
// left out, as they are from llms.txt.

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const DOCS_PLUGIN = 'docusaurus-plugin-content-docs';
const SKIP_PLUGINS = new Set(['sample_docs']);
const SKIP_FOLDERS = { api: new Set(['Sample APIs']) };

const stripFrontmatter = (text) => text.replace(/^---\n[\s\S]*?\n---\n/, '');

const git = (cmd, cwd) => {
  try { return execSync(`git ${cmd}`, { cwd, stdio: ['ignore', 'pipe', 'ignore'] }).toString().trim(); } catch { return ''; }
};

// Category label -> canonical generated-index slug, read from the built pages
// (same rule as llms-txt.js: the base slug wins over "-1"/"-2" collision variants).
function categorySlugs(outDir) {
  const dir = path.join(outDir, 'docs', 'category');
  const slugs = {};
  if (!fs.existsSync(dir)) return slugs;
  for (const file of fs.readdirSync(dir).sort()) {
    if (!file.endsWith('.html')) continue;
    const slug = file.slice(0, -5);
    const m = fs.readFileSync(path.join(dir, file), 'utf8').match(/<title[^>]*>([^<|]+?)\s*\|/);
    if (!m) continue;
    const label = m[1].replace(/&amp;/g, '&').trim();
    if (!slugs[label] || !/-\d+$/.test(slug)) slugs[label] = slug;
  }
  return slugs;
}

const readJson = (p) => {
  try { return JSON.parse(fs.readFileSync(p, 'utf8')); } catch { return null; }
};

module.exports = function kbManifestPlugin(context) {
  let pages = [];
  let tagPages = {};
  return {
    name: 'kb-manifest',

    async allContentLoaded({ allContent }) {
      if (!process.env.KB_MANIFEST) return;
      const { siteDir } = context;
      pages = [];
      tagPages = {};
      for (const [pluginId, content] of Object.entries(allContent[DOCS_PLUGIN] || {})) {
        if (SKIP_PLUGINS.has(pluginId)) continue;
        for (const version of content.loadedVersions || []) {
          for (const doc of version.docs || []) {
            if (doc.draft || doc.unlisted) continue;
            const file = path.join(siteDir, doc.source.replace(/^@site\//, ''));
            const rel = path.relative(siteDir, file);
            // Top folder under the plugin root ("docs/ArrayMorph/how-to.md" -> "ArrayMorph").
            const parts = rel.split(path.sep);
            const folder = parts.length > 2 ? parts[1] : '';
            if (SKIP_FOLDERS[pluginId] && SKIP_FOLDERS[pluginId].has(folder)) continue;
            let body = '';
            try { body = stripFrontmatter(fs.readFileSync(file, 'utf8')); } catch { continue; }
            if (pluginId === 'docs') {
              // Tag label -> its listing page (slugs aren't predictable: "Release 2026-07" -> release-2026-07-a).
              for (const t of doc.tags || []) if (t.permalink) tagPages[t.label] = t.permalink;
            }
            const category = folder ? readJson(path.join(siteDir, parts[0], folder, '_category_.json')) : null;
            pages.push({
              plugin: pluginId,
              id: doc.id,
              source: rel.split(path.sep).join('/'),
              folder,
              folder_label: (category && category.label) || folder,
              title: doc.title,
              description: doc.description || '',
              permalink: doc.permalink,
              tags: (doc.tags || []).map((t) => t.label),
              last_updated: doc.lastUpdatedAt ? new Date(doc.lastUpdatedAt).toISOString() : null,
              api_info: /\.info\.mdx$/.test(rel),
              body,
            });
          }
        }
      }
    },

    async postBuild({ outDir }) {
      if (!process.env.KB_MANIFEST) return;
      const { siteDir, siteConfig } = context;
      const origin = siteConfig.url.replace(/\/$/, '');
      const repoRoot = git('rev-parse --show-toplevel', siteDir) || siteDir;
      const manifest = {
        schema: 1,
        generated_at: new Date().toISOString(),
        site: {
          title: siteConfig.title,
          origin,
          base_url: siteConfig.baseUrl,
          // The checked-out commit (in a workflow_run job GITHUB_SHA is main's head, not the deployed commit).
          commit: git('rev-parse HEAD', repoRoot) || process.env.GITHUB_SHA || null,
          version: git('describe --tags --abbrev=0 --match "v[0-9]*"', repoRoot) || null,
        },
        category_slugs: categorySlugs(outDir),
        tag_pages: tagPages,
        pages: pages.sort((a, b) => a.permalink.localeCompare(b.permalink)),
      };
      const out = path.join(outDir, 'kb-manifest.json');
      fs.writeFileSync(out, JSON.stringify(manifest));
      console.log(`[kb-manifest] ${manifest.pages.length} pages -> ${path.relative(siteDir, out)}`);
    },
  };
};
