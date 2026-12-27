/** @type {import('next').NextConfig} */
const backendUrl = process.env.DOCUMENTS_API_URL || "https://127.0.0.1:8443";

const nextConfig = {
  // Keep static generation within the memory budget of the local build machine.
  experimental: { cpus: 1 },
  reactStrictMode: true,
  devIndicators: false,
  env: { NEXT_PUBLIC_DOCUMENTS_MODE: process.env.DOCUMENTS_API_URL ? "live" : "demo" },
  async rewrites() {
    if (!process.env.DOCUMENTS_API_URL) return [];
    return [
      {
        source: "/api/documents/:path*",
        destination: `${backendUrl}/:path*`,
      },
    ];
  },
};

export default nextConfig;
