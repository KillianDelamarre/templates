import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // The Dockerfile sets this to get a small, self-contained build.
  output: process.env.STANDALONE ? "standalone" : undefined,
  // AGENTS.md is written by hand. These stop Next.js from adding to it.
  agentRules: false,
  experimental: { agentUpgrade: false },
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
