import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  output: "standalone", // minimal runtime bundle for the Docker image
};

export default nextConfig;
