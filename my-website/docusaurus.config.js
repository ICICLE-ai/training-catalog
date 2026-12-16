import { themes as prismThemes } from 'prism-react-renderer';

// Load environment variables from .env file (for local development only)
// In production/CI, these come from GitHub Secrets or environment variables
// Check for CI environment or production mode to skip .env loading
const isCI = process.env.CI === 'true' || process.env.GITHUB_ACTIONS === 'true';
if (!isCI && process.env.NODE_ENV !== 'production') {
  require('dotenv').config();
}

// This runs in Node.js - Don't use client-side code here (browser APIs, JSX..)

const config = {
  title: 'ICICLE AI Institute - Training Catalog',
  //tagline: 'Welcome to the Official Documentation Hub for ICICLE AI Institute \nExplore a centralized repository featuring component and API documentation, educational resources for both youth and professionals, workshop materials, ICICLE in a Nutshell videos, and much more.\nEasily filter content by tags or browse freely through our well-organized documentation to find exactly what you need.',
  favicon: 'img/favicon.ico',
  markdown: {
    mermaid: true,   // <-- ENABLE MERMAID SUPPORT
  },
  customFields: {
    // Meta description for the home page and the summary line of build/llms.txt.
    siteDescription:
      'Tutorials, how-to guides, explanations and API references for NSF ICICLE AI Institute software, plus education and workshop materials.',
    heroHeading: 'Welcome to the Official Documentation Hub for ICICLE AI Institute',
    heroDescription:`
        <p>
          Explore a centralized repository featuring component and API documentation, educational resources for both youth and professionals, workshop materials, ICICLE in a Nutshell videos, and much more.
          Easily filter content by tags or browse freely through our well-organized documentation to find exactly what you need. <br> <br>

          <b>Video walkthrough of the ICICLE AI Institute Training Catalog and its key features below.<b> <br><br>

          <iframe 
              width="100%" 
              height="400" 
              src="https://www.youtube.com/embed/8GHWQWrGesw" 
              title="Video walkthrough of the website and its key features"
              frameborder="0" 
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
              allowfullscreen>
            </iframe>
        </p>
      `
    },

  // // Set the production url of your site here
  // url: 'https://your-docusaurus-site.example.com',
  // // Set the /<baseUrl>/ pathname under which your site is served
  // // For GitHub pages deployment, it is often '/<projectName>/'
  // baseUrl: '/',


  url: 'https://icicle-ai.github.io', // Your GitHub Pages root (lowercase so canonical links match the sitemap)
  baseUrl: '/training-catalog/', // The repository name, with a trailing slash
  organizationName: 'ICICLE-ai', // Your GitHub organization name
  projectName: 'training-catalog', // Your GitHub repository name
  deploymentBranch: 'gh-pages', // This is where GitHub Pages will be deployed
  trailingSlash: false, // Helps with correct URL resolution


  // GitHub pages deployment config.
  // If you aren't using GitHub pages, you don't need these.

  onBrokenLinks: 'warn',
  onBrokenMarkdownLinks: 'warn',

  // Even if you don't use internationalization, you can use this field to set
  // useful metadata like html lang. For example, if your site is Chinese, you
  // may want to replace "en" with "zh-Hans".
  i18n: {
    defaultLocale: 'en',
    locales: ['en'],
  },

  scripts: [
    // {
    //   src: process.env.UMAMI_DATA_HOST_URL, //Correct Umami tracking script URL
    //   async: true,
    //   defer: true,
    //   data-website-id: process.env.UMAMI_WEBSITE_ID, //  Umami website ID
    // },
    // Note: outbound-tracking.js is loaded via clientModules, not as a script
  ],

  presets: [
    [
      'classic',
      {
        docs: false,
        sitemap: {
          // Contributor templates stay browsable but out of search results
          // (src/plugins/llms-txt.js also marks them noindex).
          ignorePatterns: [
            '/training-catalog/sample_docs/**',
            '/training-catalog/api/Sample APIs/**',
            '/training-catalog/api/Sample%20APIs/**',
            '/training-catalog/api/tags/sample-api',
          ],
        },
        theme: {
          customCss: './src/css/custom.css',
        },
      },
    ],
  ],

  themes: [
    'docusaurus-theme-openapi-docs',
    '@docusaurus/theme-mermaid',
  ],

  plugins: [
    require.resolve('./src/plugins/llms-txt.js'), // llms.txt, llms-full.txt, noindex on templates
    require.resolve('./src/plugins/kb-manifest.js'), // build/kb-manifest.json, only when KB_MANIFEST=1 (kb/ingest.py)
    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'docs',
        path: 'docs', // this is where all the folder containning .md files are present
        sidebarPath: './sidebars.js',
        include: ['**/*.{md,mdx}'],   
        routeBasePath: 'docs', // this is for the url
        // docItemComponent: '@theme/ApiItem',  //Not needed for normal docs
        tagsBasePath: 'tags',
        showLastUpdateTime: true,
      },
  
    ],
    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'api',                // plugin ID (must be unique)
        path: 'api-docs',         // folder with .mdx for API docs
        routeBasePath: 'api',     // for the url
        sidebarPath: './sidebars.js',
        docItemComponent: '@theme/ApiItem', 
        showLastUpdateTime: true,
      },
    ],
    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'Education',
        path: 'Education', // this is where all the folder containning .md files are present
        sidebarPath: './sidebars.js',
        routeBasePath: 'Education', // this is for the url
        tagsBasePath: 'tags',
        showLastUpdateTime: true,
      },
  
    ],

    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'workshops',
        path: 'workshops', // this is where all the folder containning .md files are present
        sidebarPath: './sidebars.js',
        routeBasePath: 'workshops', // this is for the url
        tagsBasePath: 'tags',
        showLastUpdateTime: true,
      },
  
    ],

    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'sample_docs',
        path: 'sample_docs', // this is where all the folder containning .md files are present
        sidebarPath: './sidebars.js',
        routeBasePath: 'sample_docs', // this is for the url
        tagsBasePath: 'tags',
        showLastUpdateTime: true,
      },
  
    ],

    [
      '@docusaurus/plugin-content-docs',
      {
        id: 'other_resources',
        path: 'other_resources', // this is where all the folder containning .md files are present
        sidebarPath: './sidebars.js',
        routeBasePath: 'other_resources', // this is for the url
        tagsBasePath: 'tags',
        showLastUpdateTime: true,
      },
  
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          sample_2: {
            specPath: 'api_config_files/sample_apis.json', // Path to OpenAPI spec
            outputDir: 'api-docs/Sample APIs', // API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-faf', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          faf_apis: {
            specPath: 'api_config_files/faf_API.json', // Path to OpenAPI spec
            outputDir: 'api-docs/FAF APIs', // API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-patra-knowledge-base', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          'patra-knowledge-base': {
            specPath: 'api_config_files/patra-knowledge-base.json',
            outputDir: 'api-docs/Patra Knowledge Base',
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-icicle-vector-db-service', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          'icicle-vector-db-service-v2': {
            specPath: 'api_config_files/icicle-vector-db-service-v2.json', // V2 OpenAPI spec
            outputDir: 'api-docs/ICICLE Vector DB Service/v2', // V2 API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
          'icicle-vector-db-service-v1': {
            specPath: 'api_config_files/icicle-vector-db-service-v1.json', // V1 OpenAPI spec
            outputDir: 'api-docs/ICICLE Vector DB Service/v1', // V1 API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-icicle-embedding-service', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          'icicle-embedding-service-v2': {
            specPath: 'api_config_files/icicle-embedding-service-v2.json', // V2 OpenAPI spec
            outputDir: 'api-docs/ICICLE Embedding Service/v2', // V2 API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
          'icicle-embedding-service-v1': {
            specPath: 'api_config_files/icicle-embedding-service-v1.json', // V1 OpenAPI spec
            outputDir: 'api-docs/ICICLE Embedding Service/v1', // V1 API docs location
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-scienceagent-interface', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          'scienceagent-interface': {
            specPath: 'api_config_files/scienceagent-interface.json',
            outputDir: 'api-docs/ScienceAgent Interface',
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      'docusaurus-plugin-openapi-docs',
      {
        id: 'openapi-feast', // Plugin ID
        docsPluginId: 'api', // Associate it with API docs
        config: {
          'feast': {
            specPath: 'api_config_files/feast.json',
            outputDir: 'api-docs/FEAST',
            sidebarOptions: {
              groupPathsBy: "tag",
            },
          },
        },
      },
    ],

    [
      "@dipakparmar/docusaurus-plugin-umami",
        /** @type {import('@dipakparmar/docusaurus-plugin-umami').Options} */
        ({
          websiteID: process.env.UMAMI_WEBSITE_ID, // Required - use env var for security
          analyticsDomain: process.env.UMAMI_ANALYTICS_DOMAIN, // Required
          dataHostURL: process.env.UMAMI_DATA_HOST_URL, //Required
          dataAutoTrack: false, // Optional
          dataDoNotTrack: false, // Optional
          dataCache: false, // Optional
          dataDomains: process.env.UMAMI_DATA_DOMAINS, // comma separated list of domains, *Recommended*
        }),
    ],

    [
      require.resolve('docusaurus-lunr-search'),
      {
        languages: ['en'],
        indexBaseUrl: true,
        highlightResult: true,
        maxHits: 8,
        docsRouteBasePath: [
          'docs',
          'api',
          'Education',
          'workshops',
          'sample_docs',
          'other_resources'
        ],
      },
    ],

  ],

  clientModules: [require.resolve('./static/js/outbound-tracking.js')],
  
  themeConfig: {
    image: 'img/ICICLE_logo.jpg',
    navbar: {
      title: 'ICICLE AI Institute Training Catalog',
      logo: {
        alt: 'ICICLE AI Institute logo',
        src: 'img/ICICLE_logo.jpg',
      },
      items: [
        { to: '/training-catalog/docs/intro', label: 'Documentation', position: 'left' },
        { to: '/training-catalog/api/intro', label: 'APIs', position: 'left' }, // API Docs
        { to: '/training-catalog/Education/intro', label: 'Education', position: 'left' }, // Education 
        { to: '/training-catalog/other_resources/intro', label: 'Resources', position: 'left' }, 
        { to: '/training-catalog/workshops/intro', label: 'Workshops', position: 'left' },   
        { to: '/training-catalog/sample_docs/intro', label: 'Sample Documentation', position: 'left' },
        { type: 'dropdown', label: 'Tags',  position: 'left' ,items: [
            {
              label: 'Documentation Tags',
              to: '/training-catalog/docs/tags',
            },
            {
              label: 'Education Tags',
              to: '/training-catalog/Education/tags',
            },
            {
              label: 'API Tags',
              to: '/training-catalog/api/tags',
            },
          ],
        },
        { type: 'search', position: 'right',},
      ],
    },
    footer: {
      style: 'dark',
      copyright: `© ${new Date().getFullYear()} National Science Foundation (NSF) funded AI institute for Intelligent Cyberinfrastructure with Computational Learning in the Environment (ICICLE) (OAC 2112606). Learn more about <a href="https://icicle.ai/" target="_blank" rel="noopener noreferrer">ICICLE AI Institute.</a>`,
    },
    prism: {
      theme: prismThemes.github,
      darkTheme: prismThemes.dracula,
    },
  },
};

module.exports = config;
