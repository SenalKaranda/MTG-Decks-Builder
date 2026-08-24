<script lang="ts">
	import { onMount } from 'svelte';
	import { goto } from '$app/navigation';
	import { decks } from '$lib/decks.svelte';

	const FORMATS = ['freeform', 'standard', 'pioneer', 'modern', 'legacy', 'vintage', 'pauper'];

	let newName = $state('');
	let newFormat = $state('modern');
	let newSideboard = $state(true);
	let creating = $state(false);

	let showImport = $state(false);
	let importKind = $state<'text' | 'arena'>('text');
	let importText = $state('');
	let importName = $state('');
	let importFmt = $state('modern');
	let importMsg = $state<string | null>(null);

	onMount(() => decks.refreshList());

	async function create() {
		if (!newName.trim()) return;
		creating = true;
		try {
			const d = await decks.create(newName.trim(), newFormat, newSideboard);
			newName = '';
			await decks.setActive(d.id);
			goto(`/decks/${d.id}`);
		} finally {
			creating = false;
		}
	}

	async function runImport() {
		if (!importText.trim()) return;
		const res = await decks.importDeck(
			importKind,
			importText,
			importName.trim() || 'Imported deck',
			importFmt
		);
		importMsg =
			`Imported ${res.resolved} line${res.resolved === 1 ? '' : 's'}` +
			(res.unresolved.length ? ` · ${res.unresolved.length} unresolved` : '');
		if (res.unresolved.length === 0) {
			await decks.setActive(res.deck_id);
			goto(`/decks/${res.deck_id}`);
		}
	}

	async function del(id: number, name: string) {
		if (confirm(`Delete deck “${name}”? This cannot be undone.`)) await decks.remove(id);
	}
</script>

<div class="head">
	<h1>Decks</h1>
	<button class="ghost" onclick={() => (showImport = !showImport)}>Import…</button>
</div>

<form class="newdeck" onsubmit={(e) => (e.preventDefault(), create())}>
	<input placeholder="New deck name" bind:value={newName} />
	<select bind:value={newFormat}>
		{#each FORMATS as f (f)}<option value={f}>{f}</option>{/each}
	</select>
	<label class="sbcheck" title="Add a sideboard to this deck">
		<input type="checkbox" bind:checked={newSideboard} /> Sideboard
	</label>
	<button type="submit" disabled={creating || !newName.trim()}>Create</button>
</form>

{#if showImport}
	<div class="import">
		<div class="irow">
			<select bind:value={importKind}>
				<option value="text">Plain text</option>
				<option value="arena">MTG Arena</option>
			</select>
			<input class="iname" placeholder="Deck name" bind:value={importName} />
			<select bind:value={importFmt}>
				{#each FORMATS as f (f)}<option value={f}>{f}</option>{/each}
			</select>
			<button onclick={runImport} disabled={!importText.trim()}>Import</button>
		</div>
		<textarea
			placeholder={'4 Lightning Bolt\n20 Mountain\n\nSideboard\n2 Pyroblast'}
			bind:value={importText}
		></textarea>
		{#if importMsg}<p class="imsg">{importMsg}</p>{/if}
	</div>
{/if}

{#if decks.error}<p class="err">⚠ {decks.error}</p>{/if}

{#if decks.decks.length === 0}
	<p class="empty">No decks yet. Create one above, or import a list.</p>
{:else}
	<ul class="grid">
		{#each decks.decks as d (d.id)}
			<li class="card" class:active={decks.activeId === d.id}>
				<a class="open" href={`/decks/${d.id}`}>
					<span class="name">{d.name}</span>
					<span class="meta">{d.format} · {d.main_count} cards{d.side_count ? ` · SB ${d.side_count}` : ''}</span>
				</a>
				<div class="actions">
					<button
						class="setactive"
						class:on={decks.activeId === d.id}
						onclick={() => decks.setActive(decks.activeId === d.id ? null : d.id)}
						title="Set as the active deck for adding cards"
					>
						{decks.activeId === d.id ? '★ Active' : '☆ Set active'}
					</button>
					<button class="del" onclick={() => del(d.id, d.name)} title="Delete deck">🗑</button>
				</div>
			</li>
		{/each}
	</ul>
{/if}

<style>
	.head {
		display: flex;
		align-items: center;
		justify-content: space-between;
	}
	h1 {
		font-size: 1.4rem;
	}
	.ghost {
		background: transparent;
		border: 1px solid #3a3a3a;
		color: #ccc;
		border-radius: 6px;
		padding: 0.4rem 0.8rem;
		cursor: pointer;
	}
	.ghost:hover {
		border-color: var(--accent);
	}
	.newdeck {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		margin: 0.5rem 0 1rem;
	}
	.sbcheck {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		font-size: 0.85rem;
		color: #ccc;
		white-space: nowrap;
		cursor: pointer;
	}
	.import {
		background: #141414;
		border: 1px solid #262626;
		border-radius: 10px;
		padding: 0.75rem;
		margin-bottom: 1rem;
	}
	.irow {
		display: flex;
		gap: 0.5rem;
		margin-bottom: 0.5rem;
	}
	.iname {
		flex: 1;
	}
	textarea {
		width: 100%;
		min-height: 140px;
		background: #111;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.5rem;
		font-family: ui-monospace, monospace;
		font-size: 0.85rem;
		box-sizing: border-box;
	}
	.imsg {
		color: #aaa;
		font-size: 0.85rem;
	}
	input,
	select,
	button {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.45rem 0.6rem;
		font-size: 0.88rem;
	}
	.newdeck button[type='submit'] {
		background: var(--accent);
		color: #111;
		font-weight: 600;
		cursor: pointer;
		border-color: var(--accent);
	}
	button {
		cursor: pointer;
	}
	.err {
		color: #f08c8c;
	}
	.empty {
		color: #888;
		margin-top: 2rem;
	}
	.grid {
		list-style: none;
		padding: 0;
		display: grid;
		grid-template-columns: repeat(auto-fill, minmax(240px, 1fr));
		gap: 0.75rem;
	}
	.card {
		background: #161616;
		border: 1px solid #2a2a2a;
		border-radius: 10px;
		padding: 0.85rem;
		display: flex;
		flex-direction: column;
		gap: 0.6rem;
	}
	.card.active {
		border-color: var(--accent);
	}
	.open {
		text-decoration: none;
		color: inherit;
		display: flex;
		flex-direction: column;
		gap: 0.2rem;
	}
	.name {
		font-weight: 600;
		font-size: 1.05rem;
	}
	.meta {
		color: #888;
		font-size: 0.82rem;
		text-transform: capitalize;
	}
	.actions {
		display: flex;
		justify-content: space-between;
		gap: 0.4rem;
	}
	.setactive {
		font-size: 0.78rem;
		padding: 0.3rem 0.55rem;
	}
	.setactive.on {
		border-color: var(--accent);
		color: var(--accent);
	}
	.del {
		font-size: 0.85rem;
		padding: 0.3rem 0.5rem;
	}
	.del:hover {
		border-color: #a33;
	}
</style>
