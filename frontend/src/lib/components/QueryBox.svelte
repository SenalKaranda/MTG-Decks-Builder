<script lang="ts">
	import { search } from '$lib/search.svelte';

	let timer: ReturnType<typeof setTimeout> | undefined;

	function onInput() {
		clearTimeout(timer);
		timer = setTimeout(() => search.run(true), 300);
	}

	function onSubmit(e: Event) {
		e.preventDefault();
		clearTimeout(timer);
		search.run(true);
	}
</script>

<form class="qbox" onsubmit={onSubmit}>
	<input
		type="search"
		placeholder="Search — e.g.  t:creature c:r cmc<=2 f:modern  or just  lightning"
		bind:value={search.freeText}
		oninput={onInput}
		spellcheck="false"
		autocomplete="off"
	/>
	<button type="submit">Search</button>
</form>

<style>
	.qbox {
		display: flex;
		gap: 0.5rem;
	}
	input {
		flex: 1;
		padding: 0.65rem 0.85rem;
		font-size: 1rem;
		border-radius: 8px;
		border: 1px solid #3a3a3a;
		background: #161616;
		color: #eee;
	}
	input:focus {
		outline: none;
		border-color: var(--accent);
	}
	button {
		padding: 0 1.2rem;
		border: none;
		border-radius: 8px;
		background: var(--accent);
		color: #111;
		font-weight: 600;
		cursor: pointer;
	}
	button:hover {
		filter: brightness(1.08);
	}
</style>
