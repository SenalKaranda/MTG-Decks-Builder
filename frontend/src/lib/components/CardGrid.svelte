<script lang="ts">
	import type { Card } from '$lib/types';
	import CardTile from './CardTile.svelte';

	let {
		cards,
		loading,
		columns = 8,
		onselect
	}: { cards: Card[]; loading: boolean; columns?: number; onselect: (c: Card) => void } = $props();
</script>

<div
	class="grid"
	class:dim={loading}
	style="grid-template-columns: repeat({columns}, minmax(0, 1fr))"
>
	{#each cards as card (card.id)}
		<CardTile {card} {onselect} />
	{/each}
</div>

{#if !loading && cards.length === 0}
	<p class="empty">No cards match. Try loosening your filters.</p>
{/if}

<style>
	.grid {
		display: grid;
		gap: 0.85rem;
		transition: opacity 0.15s ease;
	}
	.grid.dim {
		opacity: 0.45;
		pointer-events: none;
	}
	.empty {
		text-align: center;
		color: #888;
		margin-top: 3rem;
	}
</style>
