<script lang="ts">
	import type { Board, Card } from '$lib/types';
	import { faceImages, hasMultipleFaces } from '$lib/faces';
	import { decks } from '$lib/decks.svelte';
	import ManaCost from './ManaCost.svelte';

	let { card, onclose }: { card: Card; onclose: () => void } = $props();

	const flipImgs = $derived(faceImages(card));
	const multi = $derived(hasMultipleFaces(card));
	let face = $state(0);

	const img = $derived(
		flipImgs ? flipImgs[face] : (card.image_uris?.large ?? card.image_uris?.normal ?? null)
	);

	const FORMATS = ['standard', 'pioneer', 'modern', 'legacy', 'vintage', 'pauper'];
	const usd = $derived(card.prices?.usd ?? card.prices?.usd_foil ?? null);

	const mainQty = $derived(decks.currentQty(card.id, 'main'));
	const sideQty = $derived(decks.currentQty(card.id, 'side'));
	function add(board: Board) {
		decks.addCard(card, board, 1);
	}
</script>

<svelte:window onkeydown={(e) => e.key === 'Escape' && onclose()} />

<div class="overlay">
	<button class="backdrop" onclick={onclose} aria-label="Close"></button>
	<div class="panel">
		<button class="close" onclick={onclose} aria-label="Close">×</button>
		<div class="body">
			<div class="art-col">
				{#if img}
					<img class="art" src={img} alt={card.name} />
				{/if}
				{#if flipImgs}
					<button class="flipbtn" onclick={() => (face = face ? 0 : 1)}>
						⟳ Flip to {card.faces![face ? 0 : 1].name}
					</button>
				{/if}
			</div>

			<div class="info">
				{#if flipImgs}
					{@const f = card.faces![face]}
					<header>
						<h2>{f.name}</h2>
						<div class="mana"><ManaCost cost={f.mana_cost} /></div>
					</header>
					<p class="type">{f.type_line}</p>
					{#if f.oracle_text}<p class="oracle">{f.oracle_text}</p>{/if}
					{#if f.power != null && f.toughness != null}<p class="pt">{f.power}/{f.toughness}</p>{/if}
					{#if f.loyalty}<p class="pt">Loyalty {f.loyalty}</p>{/if}
				{:else if multi}
					{#each card.faces! as f, i (i)}
						<section class="faceblock">
							<header>
								<h3>{f.name}</h3>
								<div class="mana"><ManaCost cost={f.mana_cost} /></div>
							</header>
							<p class="type">{f.type_line}</p>
							{#if f.oracle_text}<p class="oracle">{f.oracle_text}</p>{/if}
							{#if f.power != null && f.toughness != null}<p class="pt">{f.power}/{f.toughness}</p>{/if}
						</section>
					{/each}
				{:else}
					<header>
						<h2>{card.name}</h2>
						<div class="mana"><ManaCost cost={card.mana_cost} /></div>
					</header>
					<p class="type">{card.type_line}</p>
					{#if card.oracle_text}<p class="oracle">{card.oracle_text}</p>{/if}
					{#if card.power != null && card.toughness != null}<p class="pt">{card.power}/{card.toughness}</p>{/if}
					{#if card.loyalty}<p class="pt">Loyalty {card.loyalty}</p>{/if}
				{/if}

				<dl class="meta">
					<dt>Set</dt>
					<dd>{card.set_name} ({card.set_code.toUpperCase()}) · #{card.collector_number}</dd>
					<dt>Rarity</dt>
					<dd class="cap">{card.rarity}</dd>
					{#if usd}
						<dt>Price</dt>
						<dd>${usd}</dd>
					{/if}
				</dl>

				<div class="legal">
					{#each FORMATS as f (f)}
						{@const status = card.legalities[f] ?? 'not_legal'}
						<span class="leg {status === 'legal' ? 'ok' : status === 'banned' ? 'ban' : 'no'}">{f}</span>
					{/each}
				</div>

				<div class="adddeck">
					{#if decks.active}
						<span class="alabel">Add to <strong>{decks.active.name}</strong></span>
						<button onclick={() => add('main')}>+ Mainboard{mainQty ? ` (${mainQty})` : ''}</button>
						<button onclick={() => add('side')}>+ Sideboard{sideQty ? ` (${sideQty})` : ''}</button>
					{:else}
						<span class="alabel muted">Pick an active deck to add cards →</span>
						<a href="/decks">Decks</a>
					{/if}
				</div>
			</div>
		</div>
	</div>
</div>

<style>
	.overlay {
		position: fixed;
		inset: 0;
		background: rgba(0, 0, 0, 0.7);
		display: flex;
		align-items: center;
		justify-content: center;
		z-index: 100;
		padding: 1rem;
	}
	.backdrop {
		position: absolute;
		inset: 0;
		background: transparent;
		border: none;
		cursor: default;
		padding: 0;
		margin: 0;
	}
	.panel {
		background: #1c1c1c;
		border: 1px solid #333;
		border-radius: 12px;
		max-width: 760px;
		width: 100%;
		max-height: 90vh;
		overflow: auto;
		position: relative;
		z-index: 1;
	}
	.close {
		position: absolute;
		top: 0.5rem;
		right: 0.75rem;
		background: none;
		border: none;
		color: #aaa;
		font-size: 1.8rem;
		line-height: 1;
		cursor: pointer;
	}
	.close:hover {
		color: #fff;
	}
	.body {
		display: flex;
		gap: 1.5rem;
		padding: 1.5rem;
	}
	.art-col {
		flex-shrink: 0;
		display: flex;
		flex-direction: column;
		gap: 0.6rem;
		align-items: center;
	}
	.art {
		width: 280px;
		border-radius: 12px;
		display: block;
	}
	.flipbtn {
		background: #2a2a2a;
		border: 1px solid #3a3a3a;
		color: var(--accent);
		border-radius: 8px;
		padding: 0.45rem 0.7rem;
		cursor: pointer;
		font-size: 0.85rem;
		width: 100%;
	}
	.flipbtn:hover {
		border-color: var(--accent);
	}
	.info {
		flex: 1;
		min-width: 0;
	}
	header {
		display: flex;
		justify-content: space-between;
		gap: 1rem;
		align-items: flex-start;
	}
	h2 {
		margin: 0;
		font-size: 1.35rem;
	}
	h3 {
		margin: 0;
		font-size: 1.1rem;
	}
	.faceblock {
		padding-bottom: 0.75rem;
		margin-bottom: 0.75rem;
		border-bottom: 1px solid #2c2c2c;
	}
	.faceblock:last-of-type {
		border-bottom: none;
	}
	.mana {
		display: flex;
		gap: 1px;
		flex-shrink: 0;
		font-size: 1.05rem;
	}
	.type {
		color: #bbb;
		margin: 0.4rem 0;
	}
	.oracle {
		white-space: pre-wrap;
		line-height: 1.5;
		color: #ddd;
	}
	.pt {
		font-weight: 700;
		margin: 0.3rem 0;
	}
	.meta {
		display: grid;
		grid-template-columns: auto 1fr;
		gap: 0.2rem 0.8rem;
		margin: 1rem 0;
		font-size: 0.85rem;
	}
	.meta dt {
		color: #888;
	}
	.meta dd {
		margin: 0;
	}
	.cap {
		text-transform: capitalize;
	}
	.legal {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem;
	}
	.leg {
		font-size: 0.72rem;
		padding: 0.15rem 0.5rem;
		border-radius: 4px;
		text-transform: capitalize;
		border: 1px solid #333;
	}
	.leg.ok {
		background: #16361f;
		color: #6fdc8c;
		border-color: #1f5130;
	}
	.leg.no {
		background: #2a2a2a;
		color: #777;
	}
	.leg.ban {
		background: #3a1717;
		color: #f08c8c;
		border-color: #5a2020;
	}
	.adddeck {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.5rem;
		margin-top: 1.1rem;
		padding-top: 0.9rem;
		border-top: 1px solid #2c2c2c;
	}
	.alabel {
		font-size: 0.85rem;
		color: #ccc;
	}
	.alabel.muted {
		color: #888;
	}
	.adddeck button {
		background: var(--accent);
		border: none;
		color: #111;
		font-weight: 600;
		border-radius: 6px;
		padding: 0.35rem 0.65rem;
		cursor: pointer;
		font-size: 0.82rem;
	}
	.adddeck button:hover {
		filter: brightness(1.08);
	}
	.adddeck a {
		color: var(--accent);
	}
	@media (max-width: 640px) {
		.body {
			flex-direction: column;
		}
		.art-col {
			width: 100%;
		}
	}
</style>
