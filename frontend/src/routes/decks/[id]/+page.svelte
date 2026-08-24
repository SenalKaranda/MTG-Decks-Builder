<script lang="ts">
	import { page } from '$app/stores';
	import { goto } from '$app/navigation';
	import { decks } from '$lib/decks.svelte';
	import { exportDeck } from '$lib/api';
	import type { Card } from '$lib/types';
	import DeckBoard from '$lib/components/DeckBoard.svelte';
	import DeckStats from '$lib/components/DeckStats.svelte';
	import ValidationBanner from '$lib/components/ValidationBanner.svelte';
	import CardDetail from '$lib/components/CardDetail.svelte';

	const FORMATS = ['freeform', 'standard', 'pioneer', 'modern', 'legacy', 'vintage', 'pauper'];

	const id = $derived(Number($page.params.id));
	let selected = $state<Card | null>(null);

	// Load the deck for this route (also handles navigating between decks).
	$effect(() => {
		if (!Number.isNaN(id)) decks.setActive(id);
	});

	const deck = $derived(decks.active);
	const main = $derived(deck?.cards.filter((e) => e.board === 'main') ?? []);
	const side = $derived(deck?.cards.filter((e) => e.board === 'side') ?? []);
	// Show the sideboard if the deck opts in, or if it already has sideboard cards.
	const showSide = $derived((deck?.has_sideboard ?? false) || side.length > 0);

	async function exportAs(fmt: 'text' | 'arena' | 'json') {
		const body = await exportDeck(id, fmt);
		const blob = new Blob([body], { type: fmt === 'json' ? 'application/json' : 'text/plain' });
		const url = URL.createObjectURL(blob);
		const a = document.createElement('a');
		a.href = url;
		a.download = `${deck?.name ?? 'deck'}.${fmt === 'json' ? 'json' : 'txt'}`;
		a.click();
		URL.revokeObjectURL(url);
	}

	async function del() {
		if (deck && confirm(`Delete “${deck.name}”?`)) {
			await decks.remove(deck.id);
			goto('/decks');
		}
	}
</script>

<a class="back" href="/decks">← All decks</a>

{#if !deck}
	<p class="muted">Loading deck…</p>
{:else}
	<header class="dhead">
		<input
			class="dname"
			value={deck.name}
			onchange={(e) => decks.updateMeta({ name: e.currentTarget.value })}
		/>
		<div class="controls">
			<select value={deck.format} onchange={(e) => decks.updateMeta({ format: e.currentTarget.value })}>
				{#each FORMATS as f (f)}<option value={f}>{f}</option>{/each}
			</select>
			<label class="toggle" title="Enforce legality for this deck">
				<input
					type="checkbox"
					checked={deck.enforce_legality}
					onchange={(e) => decks.updateMeta({ enforce_legality: e.currentTarget.checked })}
				/>
				Enforce legality
			</label>
			<label class="toggle" title="Include a sideboard">
				<input
					type="checkbox"
					checked={deck.has_sideboard}
					onchange={(e) => decks.updateMeta({ has_sideboard: e.currentTarget.checked })}
				/>
				Sideboard
			</label>
			<div class="exports">
				<span class="elabel">Export</span>
				<button onclick={() => exportAs('text')}>Text</button>
				<button onclick={() => exportAs('arena')}>Arena</button>
				<button onclick={() => exportAs('json')}>JSON</button>
			</div>
			<button class="del" onclick={del} title="Delete deck">Delete</button>
		</div>
	</header>

	<div class="status">
		<span class="counts">
			{main.reduce((s, e) => s + e.qty, 0)} main{#if showSide}{' · '}{side.reduce((s, e) => s + e.qty, 0)} side{/if}
		</span>
		{#if decks.activeId === deck.id}
			<a class="addlink" href="/">+ Browse cards to add →</a>
		{:else}
			<button class="addlink" onclick={() => decks.setActive(deck.id)}>Set active to add cards</button>
		{/if}
	</div>

	<ValidationBanner validation={decks.validation} enforce={deck.enforce_legality} />

	<div class="layout">
		<div class="boards" class:single={!showSide}>
			<DeckBoard
				title="Mainboard"
				board="main"
				entries={main}
				showMove={showSide}
				onselect={(c) => (selected = c)}
			/>
			{#if showSide}
				<DeckBoard title="Sideboard" board="side" entries={side} onselect={(c) => (selected = c)} />
			{/if}
		</div>
		<aside class="statspanel">
			<h2 class="ptitle">Stats</h2>
			<DeckStats analysis={decks.analysis} />
		</aside>
	</div>
{/if}

{#if selected}
	<CardDetail card={selected} onclose={() => (selected = null)} />
{/if}

<style>
	.back {
		color: #aaa;
		text-decoration: none;
		font-size: 0.85rem;
	}
	.back:hover {
		color: #fff;
	}
	.muted {
		color: #888;
	}
	.dhead {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		justify-content: space-between;
		gap: 0.75rem;
		margin: 0.5rem 0;
	}
	.dname {
		background: transparent;
		border: none;
		border-bottom: 1px solid transparent;
		color: #fff;
		font-size: 1.4rem;
		font-weight: 700;
		padding: 0.2rem 0;
		min-width: 200px;
	}
	.dname:hover,
	.dname:focus {
		border-bottom-color: #3a3a3a;
		outline: none;
	}
	.controls {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.6rem;
	}
	select,
	button {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.35rem 0.6rem;
		font-size: 0.85rem;
		cursor: pointer;
	}
	.toggle {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		font-size: 0.85rem;
		color: #ccc;
		cursor: pointer;
	}
	.exports {
		display: inline-flex;
		align-items: center;
		gap: 0.3rem;
	}
	.elabel {
		font-size: 0.7rem;
		text-transform: uppercase;
		color: #7d7d7d;
	}
	.del {
		border-color: #5a2020;
		color: #f0a0a0;
	}
	.del:hover {
		background: #3a1717;
	}
	.status {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin: 0.5rem 0 0.75rem;
	}
	.counts {
		color: #999;
		font-size: 0.9rem;
	}
	.addlink {
		color: var(--accent);
		text-decoration: none;
		font-size: 0.88rem;
		background: none;
		border: none;
		cursor: pointer;
	}
	.layout {
		display: grid;
		grid-template-columns: 1fr 330px;
		gap: 1rem;
		margin-top: 0.75rem;
		align-items: start;
	}
	.boards {
		display: grid;
		grid-template-columns: 1fr 1fr;
		gap: 1rem;
	}
	.boards.single {
		grid-template-columns: 1fr;
	}
	.statspanel {
		background: #141414;
		border: 1px solid #262626;
		border-radius: 10px;
		padding: 0.85rem;
		position: sticky;
		top: 64px;
	}
	.ptitle {
		margin: 0 0 0.75rem;
		font-size: 1rem;
	}
	@media (max-width: 1040px) {
		.layout {
			grid-template-columns: 1fr;
		}
	}
	@media (max-width: 760px) {
		.boards {
			grid-template-columns: 1fr;
		}
	}
</style>
