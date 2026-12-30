
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { existsSync, readFileSync } from 'node:fs';

const keyPath = './.cert/192.168.1.4-key.pem';
const certPath = './.cert/192.168.1.4.pem';

const hasHttpsCertificates =
  existsSync(keyPath) && existsSync(certPath);

export default defineConfig({
  plugins: [react()],

  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,

    // Enable local HTTPS only when certificates are available.
    https: hasHttpsCertificates
      ? {
        key: readFileSync(keyPath),
        cert: readFileSync(certPath),
      }
      : undefined,

    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },

  build: {
    outDir: 'dist',
    sourcemap: false,
  },
});
