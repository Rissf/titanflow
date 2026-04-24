import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import { resolve } from 'path'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
  // Serve Design_Template assets under /design-assets in dev
  publicDir: resolve(__dirname, '../frontend/public'),
  resolve: {
    alias: {
      '@fonts': resolve(__dirname, '../Design_Template/Assets/Voith_BrandFont_1.0/WEB (WOFF)'),
      '@logo': resolve(__dirname, '../Design_Template/Assets/Voith_Logo/digital/SVG'),
    },
  },
  build: {
    outDir: resolve(__dirname, 'dist'),
    emptyOutDir: true,
  },
})
