import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react-swc';
import path from 'path';

export default defineConfig({
    plugins: [react()],

    resolve: {
        alias: {
            '@': path.resolve(__dirname, './src')
        }
    },

    publicDir: './public',
    base: '',
    build: {
        manifest: true,
        sourcemap: false,
        rollupOptions: {
            output: {
                assetFileNames: (assetInfo) =>
                    assetInfo.name?.endsWith('.css') ? 'assets/index.min.css' : '[name][extname]',
                entryFileNames: () => 'assets/index.min.js'
            }
        }
    }
});
