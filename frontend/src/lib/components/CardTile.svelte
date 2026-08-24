<script lang="ts">
	import type { Card } from '$lib/types';
	import { faceImages } from '$lib/faces';
	import { decks } from '$lib/decks.svelte';

	let { card, onselect }: { card: Card; onselect: (c: Card) => void } = $props();

	const flipImgs = $derived(faceImages(card));
	let flipped = $state(false);

	const img = $derived(
		flipImgs ? flipImgs[flipped ? 1 : 0] : (card.image_uris?.normal ?? card.image_uris?.small ?? null)
	);

	const inDeck = $derived(
		decks.currentQty(card.id, 'main') + decks.currentQty(card.id, 'side')
	);

	function flip(e: MouseEvent) {
		e.stopPropagation();
		flipped = !flipped;
	}
	function quickAdd(e: MouseEvent) {
		e.stopPropagation();
		decks.addCard(card, 'main', 1);
	}
</script>

<div class="wrap">
	<button class="tile" onclick={() => onselect(card)} title={card.name}>
		{#if img}
			<img src={img} alt={card.name} loading="lazy" />
		{:else}
			<div class="placeholder">
				<span class="ph-name">{card.name}</span>
				<span class="ph-type">{card.type_line ?? ''}</span>
			</div>
		{/if}
	</button>

	{#if decks.active}
		{#if inDeck > 0}
			<span class="badge" title={`${inDeck} in ${decks.active.name}`}>{inDeck}</span>
		{/if}
		<button class="add" onclick={quickAdd} title={`Add to ${decks.active.name} (mainboard)`} aria-label="Add to deck">+</button>
	{/if}

	{#if flipImgs}
		<button class="flip" onclick={flip} title="Flip card" aria-label="Flip card">⟳</button>
	{/if}
</div>

<style>
	.wrap {
		position: relative;
	}
	.tile {
		all: unset;
		cursor: pointer;
		display: block;
		border-radius: 4.75% / 3.5%;
		overflow: hidden;
		aspect-ratio: 488 / 680;
		background: #1a1a1a;
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.4);
		transition:
			transform 0.08s ease,
			box-shadow 0.08s ease;
	}
	.tile:hover,
	.tile:focus-visible {
		transform: translateY(-3px);
		box-shadow: 0 6px 16px rgba(0, 0, 0, 0.55);
		outline: 2px solid var(--accent);
	}
	img {
		width: 100%;
		height: 100%;
		object-fit: cover;
		display: block;
	}
	.placeholder {
		width: 100%;
		height: 100%;
		display: flex;
		flex-direction: column;
		justify-content: center;
		gap: 0.5rem;
		padding: 1rem;
		box-sizing: border-box;
		text-align: center;
		background: linear-gradient(160deg, #2a2a2a, #161616);
	}
	.ph-name {
		font-weight: 600;
		color: #eee;
	}
	.ph-type {
		font-size: 0.8rem;
		color: #999;
	}
	.add {
		position: absolute;
		top: 5%;
		right: 6%;
		width: 28px;
		height: 28px;
		border-radius: 50%;
		border: none;
		background: var(--accent);
		color: #111;
		font-size: 1.2rem;
		font-weight: 700;
		line-height: 1;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
		box-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
		opacity: 0;
		transition: opacity 0.1s ease;
	}
	.wrap:hover .add {
		opacity: 1;
	}
	.add:hover {
		filter: brightness(1.1);
	}
	.badge {
		position: absolute;
		top: 5%;
		left: 6%;
		min-width: 22px;
		height: 22px;
		padding: 0 6px;
		border-radius: 11px;
		background: rgba(0, 0, 0, 0.8);
		color: #fff;
		font-size: 0.8rem;
		font-weight: 700;
		display: flex;
		align-items: center;
		justify-content: center;
		box-shadow: 0 1px 3px rgba(0, 0, 0, 0.6);
	}
	.flip {
		position: absolute;
		bottom: 7%;
		right: 6%;
		width: 30px;
		height: 30px;
		border-radius: 50%;
		border: none;
		background: rgba(0, 0, 0, 0.72);
		color: #fff;
		font-size: 1.05rem;
		line-height: 1;
		cursor: pointer;
		display: flex;
		align-items: center;
		justify-content: center;
		box-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
		transition:
			background 0.1s ease,
			transform 0.15s ease;
	}
	.flip:hover {
		background: var(--accent);
		color: #111;
		transform: rotate(180deg);
	}
</style>
