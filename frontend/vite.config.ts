import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	plugins: [
		sveltekit({
			compilerOptions: {
				// Force runes mode for the project, except for libraries. Can be removed in svelte 6.
				runes: ({ filename }) =>
					filename.split(/[/\\]/).includes('node_modules') ? undefined : true
			},

			// Local-first SPA: static adapter with a client-side-routing fallback.
			adapter: adapter({ fallback: 'index.html' })
		})
	],
	server: {
		// Proxy API calls to the FastAPI backend during dev.
		proxy: {
			'/api': 'http://localhost:8000'
		}
	}
});
