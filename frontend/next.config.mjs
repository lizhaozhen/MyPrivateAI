/** @type {import('next').NextConfig} */
const config = {
  async redirects() {
    return [{ source: '/bills/:path*', destination: '/credit-cards/:path*', permanent: true }]
  },
  async rewrites() {
    const backend = process.env.MYPRIVATEAI_API_PROXY_TARGET ?? 'http://127.0.0.1:8000'
    return [{
      source: '/api/:path*',
      destination: `${backend.replace(/\/$/, '')}/api/:path*`,
    }]
  },
}

export default config
