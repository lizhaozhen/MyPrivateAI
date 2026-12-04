/** @type {import('next').NextConfig} */
const config = {
  async rewrites() {
    const backend = process.env.MYPRIVATEAI_API_PROXY_TARGET ?? 'http://127.0.0.1:8000'
    return [{
      source: '/api/:path*',
      destination: `${backend.replace(/\/$/, '')}/api/:path*`,
    }]
  },
}

export default config
