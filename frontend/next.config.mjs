export default {
  ...(process.env.NEXT_PUBLIC_DEMO === "1"
    ? { output: "export", basePath: "/InsureIQ-Demo", trailingSlash: true }
    : {}),
  agentRules: false,
  experimental: { agentUpgrade: false },
  devIndicators: false,
  poweredByHeader: false,
  reactStrictMode: true,
};
