import type { SidebarsConfig } from "@docusaurus/plugin-content-docs";

const sidebar: SidebarsConfig = {
  apisidebar: [
    {
      type: "doc",
      id: "ICICLE Embedding Service/v1/embed-service-v-1-api",
    },
    {
      type: "category",
      label: "v1 (deprecated)",
      items: [
        {
          type: "doc",
          id: "ICICLE Embedding Service/v1/model-info-v-1-model-get",
          label: "Model Info",
          className: "menu__list-item--deprecated api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Embedding Service/v1/embed-v-1-embed-post",
          label: "Embed",
          className: "menu__list-item--deprecated api-method post",
        },
      ],
    },
    {
      type: "category",
      label: "health",
      items: [
        {
          type: "doc",
          id: "ICICLE Embedding Service/v1/health-check-healthz-get",
          label: "Health Check",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Embedding Service/v1/ready-check-readyz-get",
          label: "Ready Check",
          className: "api-method get",
        },
      ],
    },
  ],
};

export default sidebar.apisidebar;
