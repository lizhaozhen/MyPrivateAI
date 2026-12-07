/** @type {import('next').NextConfig} */
const config = {
  ...(process.env.MYPRIVATEAI_NEXT_STANDALONE === '1' ? { output: 'standalone' } : {}),
  logging: { incomingRequests: { ignore: [/^\/api\/auth\/callback(?:\?|$)/] } },
  async redirects() {
    return [{ source: '/bills/:path*', destination: '/credit-cards/:path*', permanent: true }]
  },
  async rewrites() {
    const backend = process.env.MYPRIVATEAI_API_PROXY_TARGET || 'http://127.0.0.1:8000'
    return [{
      source: '/api/:path*',
      destination: `${backend.replace(/\/$/, '')}/api/:path*`,
    }]
  },
}

export default config
