import type { NextConfig } from "next";

// Evaluated at build time (see the ARG in the Dockerfile).
const API_URL = process.env.API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone", // minimal runtime bundle for the Docker image
  // The browser only talks to this origin; /api/* is proxied to FastAPI.
  // Same origin means the auth cookie just works and no CORS is needed.
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default nextConfig;
