<script lang="ts">
	import { onMount } from 'svelte';
	import { search } from '$lib/search.svelte';
	import type { Card } from '$lib/types';
	import QueryBox from '$lib/components/QueryBox.svelte';
	import FilterBar from '$lib/components/FilterBar.svelte';
	import CardGrid from '$lib/components/CardGrid.svelte';
	import CardDetail from '$lib/components/CardDetail.svelte';

	let selected = $state<Card | null>(null);

	onMount(() => {
		if (search.cards.length === 0) search.run(true);
	});

	const rangeStart = $derived(search.total === 0 ? 0 : (search.page - 1) * search.pageSize + 1);
	const rangeEnd = $derived(Math.min(search.page * search.pageSize, search.total));
</script>

<section class="controls">
	<QueryBox />
	<FilterBar />
</section>

{#if search.error}
	<p class="error">⚠ {search.error}</p>
{/if}

<div class="resultbar">
	<span>
		{#if search.loading && search.total === 0}
			Searching…
		{:else}
			{search.total.toLocaleString()} cards
			{#if search.total > 0}· showing {rangeStart}–{rangeEnd}{/if}
		{/if}
	</span>
	<div class="rightside">
		<label class="ctl" title="Number of columns in the grid">
			<span class="slabel">Columns</span>
			<select value={search.columns} onchange={(e) => search.setColumns(Number(e.currentTarget.value))}>
				{#each [3, 4, 5, 6, 7, 8, 9, 10, 12] as n (n)}<option value={n}>{n}</option>{/each}
			</select>
		</label>
		<label class="ctl" title="Number of rows shown per page">
			<span class="slabel">Rows</span>
			<select value={search.rows} onchange={(e) => search.setRows(Number(e.currentTarget.value))}>
				{#each [3, 4, 5, 6, 8, 10, 12, 15] as n (n)}<option value={n}>{n}</option>{/each}
			</select>
		</label>
		<label class="sortctl" title="Sort results">
			<span class="slabel">Sort</span>
			<select bind:value={search.sort} onchange={() => search.run(true)}>
				<option value="name">Name</option>
				<option value="cmc">MV ↑</option>
				<option value="cmc_desc">MV ↓</option>
				<option value="released">Newest</option>
				<option value="rarity">Rarity</option>
				<option value="set">Set</option>
			</select>
		</label>
		{#if search.pageCount > 1}
			<div class="pager">
				<button disabled={search.page <= 1} onclick={() => search.goToPage(search.page - 1)}>‹ Prev</button>
				<span class="pageno">{search.page} / {search.pageCount}</span>
				<button disabled={search.page >= search.pageCount} onclick={() => search.goToPage(search.page + 1)}>Next ›</button>
			</div>
		{/if}
	</div>
</div>

<CardGrid
	cards={search.cards}
	loading={search.loading}
	columns={search.columns}
	onselect={(c) => (selected = c)}
/>

{#if search.pageCount > 1}
	<div class="resultbar bottom">
		<span></span>
		<div class="pager">
			<button disabled={search.page <= 1} onclick={() => search.goToPage(search.page - 1)}>‹ Prev</button>
			<span class="pageno">{search.page} / {search.pageCount}</span>
			<button disabled={search.page >= search.pageCount} onclick={() => search.goToPage(search.page + 1)}>Next ›</button>
		</div>
	</div>
{/if}

{#if selected}
	<CardDetail card={selected} onclose={() => (selected = null)} />
{/if}

<style>
	.controls {
		position: sticky;
		top: 52px;
		background: var(--bg);
		padding-top: 0.75rem;
		z-index: 40;
		border-bottom: 1px solid #1d1d1d;
	}
	.error {
		color: #f08c8c;
		background: #2a1414;
		border: 1px solid #4a1f1f;
		padding: 0.6rem 0.9rem;
		border-radius: 8px;
	}
	.resultbar {
		display: flex;
		justify-content: space-between;
		align-items: center;
		color: #999;
		font-size: 0.88rem;
		margin: 0.75rem 0;
	}
	.resultbar.bottom {
		margin-top: 1.5rem;
	}
	.rightside {
		display: flex;
		align-items: center;
		gap: 1rem;
	}
	.sortctl,
	.ctl {
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
	}
	.slabel {
		font-size: 0.66rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: #7d7d7d;
	}
	.sortctl select,
	.ctl select {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.32rem 0.5rem;
		font-size: 0.82rem;
	}
	.pager {
		display: flex;
		gap: 0.5rem;
		align-items: center;
	}
	.pager button {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #ddd;
		border-radius: 6px;
		padding: 0.35rem 0.7rem;
		cursor: pointer;
	}
	.pager button:disabled {
		opacity: 0.4;
		cursor: default;
	}
	.pageno {
		min-width: 70px;
		text-align: center;
	}
</style>
