import type { SidebarsConfig } from "@docusaurus/plugin-content-docs";

const sidebar: SidebarsConfig = {
  apisidebar: [
    {
      type: "doc",
      id: "ICICLE Vector DB Service/v2/icicle-ai-vector-service-v-2-api",
    },
    {
      type: "category",
      label: "search",
      items: [
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/search-v-2-search-post",
          label: "Search a collection (similarity, mmr, hybrid or keyword)",
          className: "api-method post",
        },
      ],
    },
    {
      type: "category",
      label: "collections",
      items: [
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/list-collections-v-2-collections-get",
          label: "List collections you can read",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/purge-v-2-collections-delete",
          label: "Delete everything you own in your personal collections",
          className: "api-method delete",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/get-collection-v-2-collections-collection-get",
          label: "Get one collection",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/delete-collection-v-2-collections-collection-delete",
          label: "Delete a collection (shared: admins only; emptied, never dropped)",
          className: "api-method delete",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/add-embeddings-v-2-collections-collection-embeddings-post",
          label: "Add embeddings (batch). Creates a personal collection on first use.",
          className: "api-method post",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/list-embeddings-v-2-collections-collection-embeddings-get",
          label: "Page through embeddings (no vectors)",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/delete-embeddings-v-2-collections-collection-embeddings-delete-post",
          label: "Delete embeddings by ids, by filter, or all",
          className: "api-method post",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/get-embedding-v-2-collections-collection-embeddings-embedding-id-get",
          label: "Get one embedding",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/patch-embedding-v-2-collections-collection-embeddings-embedding-id-patch",
          label: "Update an embedding (partial)",
          className: "api-method patch",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/delete-embedding-v-2-collections-collection-embeddings-embedding-id-delete",
          label: "Delete an embedding",
          className: "api-method delete",
        },
      ],
    },
    {
      type: "category",
      label: "capabilities",
      items: [
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/capabilities-v-2-capabilities-get",
          label: "Search modes, rerankers, store features, limits",
          className: "api-method get",
        },
      ],
    },
    {
      type: "category",
      label: "health",
      items: [
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/healthz-healthz-get",
          label: "Liveness",
          className: "api-method get",
        },
        {
          type: "doc",
          id: "ICICLE Vector DB Service/v2/readyz-readyz-get",
          label: "Readiness: 200 only when the store answers",
          className: "api-method get",
        },
      ],
    },
  ],
};

export default sidebar.apisidebar;
