import type { NextConfig } from "next";

const config: NextConfig = {
  poweredByHeader: false,
  // Stream assistant replies as they arrive instead of buffering them for gzip.
  compress: false,
  async redirects() {
    return [{ source: "/", destination: "/ar", permanent: false }];
  },
};

export default config;
