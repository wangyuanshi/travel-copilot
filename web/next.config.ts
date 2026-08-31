import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  async rewrites() {
    const gw = process.env.GATEWAY_URL || "http://127.0.0.1:18766";
    return [{ source: "/api/gw/:path*", destination: `${gw}/v1/:path*` }];
  },
};

export default nextConfig;
