import react from '@vitejs/plugin-react'
import { defineConfig, type Plugin } from 'vite'

// Interfața încarcă doar propriile fișiere. pywebview are nevoie de 'unsafe-eval',
// iar Ant Design își scrie stilurile direct în pagină.
const POLICY = [
  "default-src 'none'",
  "script-src 'self' 'unsafe-eval'",
  "style-src 'self' 'unsafe-inline'",
  "img-src 'self' data:",
  "font-src 'self' data:",
  "base-uri 'none'",
  "form-action 'none'",
].join('; ')

const contentSecurityPolicy: Plugin = {
  name: 'content-security-policy',
  apply: 'build',
  transformIndexHtml: () => [
    {
      tag: 'meta',
      attrs: { 'http-equiv': 'Content-Security-Policy', content: POLICY },
      injectTo: 'head-prepend',
    },
  ],
}

// https://vite.dev/config/
export default defineConfig({
  // Căi relative, ca interfața să meargă din aplicația împachetată.
  base: './',
  // Ant Design e încărcat de pe disc, nu de pe internet, deci mărimea nu contează.
  build: { chunkSizeWarningLimit: 2000 },
  devtools: {
    // Remove this `apply` property to enable devtools for build as well
    apply: 'serve',
  },
  plugins: [react(), contentSecurityPolicy],
})
