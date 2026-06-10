/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // No ESLint config is shipped; skip lint during builds (type-checking still runs).
  eslint: { ignoreDuringBuilds: true },
};

export default nextConfig;
