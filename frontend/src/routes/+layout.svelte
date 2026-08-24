<script lang="ts">
	import favicon from '$lib/assets/favicon.svg';
	import 'mana-font/css/mana.css';
	import 'keyrune/css/keyrune.css';
	import { onMount } from 'svelte';
	import { page } from '$app/stores';
	import { decks } from '$lib/decks.svelte';
	import DeckPicker from '$lib/components/DeckPicker.svelte';

	let { children } = $props();
	onMount(() => decks.init());
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<div class="app">
	<header class="topbar">
		<a class="brand" href="/">
			<span class="logo">⬡</span> MtGDecks
		</a>
		<nav>
			<a href="/" class:active={$page.url.pathname === '/'}>Browse</a>
			<a href="/decks" class:active={$page.url.pathname.startsWith('/decks')}>Decks</a>
			<DeckPicker />
		</nav>
	</header>
	<main>
		{@render children()}
	</main>
</div>

<style>
	:global(:root) {
		--accent: #e0a83d;
		--bg: #0f0f10;
	}
	:global(html, body) {
		margin: 0;
		background: var(--bg);
		color: #e6e6e6;
		font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif;
	}
	:global(*) {
		box-sizing: border-box;
	}
	.topbar {
		display: flex;
		align-items: center;
		justify-content: space-between;
		padding: 0.7rem 1.25rem;
		border-bottom: 1px solid #222;
		position: sticky;
		top: 0;
		background: rgba(15, 15, 16, 0.95);
		backdrop-filter: blur(6px);
		z-index: 50;
	}
	.brand {
		font-weight: 700;
		font-size: 1.15rem;
		color: #fff;
		text-decoration: none;
	}
	.logo {
		color: var(--accent);
	}
	nav {
		display: flex;
		gap: 1rem;
		align-items: center;
	}
	nav a {
		color: #ccc;
		text-decoration: none;
		font-size: 0.9rem;
	}
	nav a.active {
		color: var(--accent);
	}
	main {
		max-width: 1400px;
		margin: 0 auto;
		padding: 1rem 1.25rem 4rem;
	}
</style>
