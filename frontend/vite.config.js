import {defineConfig} from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
export default defineConfig({plugins:[react(),tailwindcss()],server:{host:'0.0.0.0',proxy:{'/api':process.env.VITE_DEV_BACKEND||'http://127.0.0.1:8000','/health':process.env.VITE_DEV_BACKEND||'http://127.0.0.1:8000'}}});
