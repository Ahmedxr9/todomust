import { defineConfig } from "orval";

export default defineConfig({
  todomust: {
    input: {
      target: "./openapi.json",
    },
    output: {
      mode: "single",
      target: "./src/lib/generated/api.ts",
      schemas: "./src/lib/generated/model",
      client: "react-query",
      httpClient: "fetch",
      mock: true,
      clean: true,
      prettier: false,
      override: {
        mutator: {
          path: "./src/lib/orval-mutator.ts",
          name: "orvalRequest",
        },
      },
    },
  },
});
