import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  // Keep the project's reviewed instructions under manual control.
  agentRules: false,
  experimental: {
    agentUpgrade: "security",
  },
};

export default nextConfig;
