<script lang="ts">
	import { onMount } from 'svelte';
	import { listSets } from '$lib/api';
	import type { SetInfo } from '$lib/types';
	import { search } from '$lib/search.svelte';
	import SetIcon from './SetIcon.svelte';

	let sets = $state<SetInfo[]>([]);
	let open = $state(false);
	let query = $state('');
	// '123' = by release date (API default, newest first); 'abc' = alphabetical.
	let order = $state<'123' | 'abc'>('123');

	onMount(async () => {
		try {
			sets = await listSets();
		} catch {
			/* set list is optional */
		}
	});

	const selected = $derived(sets.find((s) => s.code === search.setCode) ?? null);

	const filtered = $derived.by(() => {
		const q = query.trim().toLowerCase();
		let list = q
			? sets.filter((s) => s.code.includes(q) || (s.name ?? '').toLowerCase().includes(q))
			: sets;
		// '123' keeps the API's release-date order; 'abc' sorts by name.
		if (order === 'abc') {
			list = [...list].sort((a, b) => (a.name ?? a.code).localeCompare(b.name ?? b.code));
		}
		return list;
	});

	function choose(code: string) {
		search.setCode = code;
		open = false;
		query = '';
		search.run(true);
	}

	function clear(e: MouseEvent) {
		e.stopPropagation();
		search.setCode = '';
		search.run(true);
	}
</script>

<div class="setpicker">
	{#if selected}
		<div class="chip selected" title={selected.name ?? selected.code}>
			<button class="chipmain" onclick={() => (open = !open)}>
				<SetIcon code={selected.code} />
				<span class="code">{selected.code.toUpperCase()}</span>
			</button>
			<button class="x" onclick={clear} aria-label="Clear set">×</button>
		</div>
	{:else}
		<button class="chip" onclick={() => (open = !open)}>
			<i class="ss ss-mtg1"></i><span class="code">Set</span>
		</button>
	{/if}

	{#if open}
		<button class="backdrop" aria-label="Close" onclick={() => (open = false)}></button>
		<div class="popover">
			<div class="order">
				<span class="olabel">Order</span>
				<div class="oseg">
					<button class="ochip" class:on={order === '123'} onclick={() => (order = '123')} title="By release date">
						123
					</button>
					<button class="ochip" class:on={order === 'abc'} onclick={() => (order = 'abc')} title="Alphabetical (A–Z)">
						ABC
					</button>
				</div>
			</div>
			<input
				class="search"
				placeholder="Search sets…"
				bind:value={query}
				autocomplete="off"
				spellcheck="false"
			/>
			<ul class="list">
				{#each filtered.slice(0, 300) as s (s.code)}
					<li>
						<button class="row" onclick={() => choose(s.code)}>
							<span class="rowicon"><SetIcon code={s.code} /></span>
							<span class="rowname">{s.name ?? s.code}</span>
							<span class="rowcode">{s.code.toUpperCase()}</span>
						</button>
					</li>
				{/each}
				{#if filtered.length === 0}
					<li class="none">No sets match.</li>
				{/if}
			</ul>
		</div>
	{/if}
</div>

<style>
	.setpicker {
		position: relative;
		display: inline-block;
	}
	.chip {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #ddd;
		border-radius: 999px;
		padding: 0.3rem 0.6rem;
		cursor: pointer;
		font-size: 0.82rem;
	}
	.chip:hover {
		border-color: var(--accent);
	}
	.chip.selected {
		border-color: var(--accent);
		color: #fff;
		gap: 0.2rem;
		padding-right: 0.4rem;
	}
	.chipmain {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
		background: none;
		border: none;
		color: inherit;
		font: inherit;
		cursor: pointer;
		padding: 0;
	}
	.chip :global(.ss),
	.row :global(.ss) {
		font-size: 1.05rem;
		line-height: 1;
	}
	.x {
		background: none;
		border: none;
		cursor: pointer;
		color: #999;
		font-size: 1rem;
		line-height: 1;
		padding: 0 0.1rem;
	}
	.x:hover {
		color: #fff;
	}
	.backdrop {
		position: fixed;
		inset: 0;
		background: transparent;
		border: none;
		z-index: 60;
		cursor: default;
	}
	.popover {
		position: absolute;
		top: calc(100% + 6px);
		left: 0;
		z-index: 61;
		width: 280px;
		background: #1c1c1c;
		border: 1px solid #3a3a3a;
		border-radius: 10px;
		box-shadow: 0 8px 24px rgba(0, 0, 0, 0.5);
		padding: 0.5rem;
	}
	.order {
		display: flex;
		align-items: center;
		justify-content: space-between;
		margin-bottom: 0.45rem;
	}
	.olabel {
		font-size: 0.66rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: #7d7d7d;
	}
	.oseg {
		display: inline-flex;
		border: 1px solid #3a3a3a;
		border-radius: 999px;
		overflow: hidden;
	}
	.ochip {
		background: #161616;
		border: none;
		color: #bbb;
		cursor: pointer;
		font-size: 0.72rem;
		font-weight: 600;
		letter-spacing: 0.03em;
		padding: 0.25rem 0.6rem;
	}
	.ochip + .ochip {
		border-left: 1px solid #3a3a3a;
	}
	.ochip:hover {
		color: #fff;
	}
	.ochip.on {
		background: var(--accent);
		color: #111;
	}
	.search {
		width: 100%;
		background: #111;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.4rem 0.55rem;
		font-size: 0.85rem;
		margin-bottom: 0.4rem;
	}
	.list {
		list-style: none;
		margin: 0;
		padding: 0;
		max-height: 320px;
		overflow: auto;
	}
	.row {
		display: flex;
		align-items: center;
		gap: 0.6rem;
		width: 100%;
		background: none;
		border: none;
		color: #ddd;
		padding: 0.35rem 0.4rem;
		border-radius: 6px;
		cursor: pointer;
		text-align: left;
	}
	.row:hover {
		background: #2a2a2a;
	}
	.rowicon {
		width: 1.3rem;
		text-align: center;
		flex-shrink: 0;
	}
	.rowname {
		flex: 1;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
		font-size: 0.85rem;
	}
	.rowcode {
		color: #888;
		font-size: 0.72rem;
		flex-shrink: 0;
	}
	.none {
		color: #888;
		padding: 0.5rem;
		font-size: 0.85rem;
	}
</style>
