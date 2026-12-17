import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  
  // Minified production build with source maps for debugging (ISS-0010). Routes are lazy-loaded in App.jsx.
  build: {
    sourcemap: true,
  },
  
  server: {
    port: 3000,
    sourcemap: true, // For development
    open: true,
    hmr: {
      overlay: true, // Show errors as overlay
    },
  },
  
  resolve: {
    extensions: ['.js', '.jsx', '.ts', '.tsx'],
    alias: {
      '@': '/src',
      '@components': '/src/components',
    }
  },
  
  // Force source maps for all files
  optimizeDeps: {
    force: true, // Force dependency pre-bundling
  },
})