/** @type {import('next').NextConfig} */
const config = {
  ...(process.env.MYPRIVATEAI_NEXT_STANDALONE === '1' ? { output: 'standalone' } : {}),
  // The README opens the dev server at 127.0.0.1; Next blocks dev resources from other hosts by default.
  allowedDevOrigins: ['127.0.0.1'],
  logging: { incomingRequests: { ignore: [/^\/api\/auth\/callback(?:\?|$)/] } },
  // Next gives up on proxied requests after 30 seconds by default; a scaled-to-zero backend may need longer to start.
  experimental: { proxyTimeout: 60_000 },
  async redirects() {
    // Old addresses from before Spending, Home loan and Net worth had their own pages; most specific first.
    return [
      ['/credit-cards/categories', '/spending/categories'], ['/bills/categories', '/spending/categories'],
      ['/credit-cards', '/spending/credit-cards'], ['/bills', '/spending/credit-cards'],
      ['/finance', '/spending'], ['/assets', '/net-worth'],
    ].map(([source, destination]) => ({ source, destination, permanent: true }))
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
