import type { SidebarsConfig } from "@docusaurus/plugin-content-docs";

const sidebar: SidebarsConfig = {
  apisidebar: [
    {
      type: "doc",
      id: "ICICLE Embedding Service/v2/embed-service-v-2-api",
    },
    {
      type: "category",
      label: "v2 (OpenAI-compatible)",
      items: [
        {
          type: "doc",
          id: "ICICLE Embedding Service/v2/list-models-v-2-models-get",
          label: "List Models",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Embedding Service/v2/get-model-v-2-models-model-id-get",
          label: "Get Model",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Embedding Service/v2/create-embeddings-v-2-embeddings-post",
          label: "Create Embeddings",
          className: "api-method post",
        },
      ],
    },
    {
      type: "category",
      label: "health",
      items: [
        {
          type: "doc",
          id: "ICICLE Embedding Service/v2/health-check-healthz-get",
          label: "Health Check",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Embedding Service/v2/ready-check-readyz-get",
          label: "Ready Check",
          className: "api-method get",
        },
      ],
    },
  ],
};

export default sidebar.apisidebar;
