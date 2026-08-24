<script lang="ts">
	import type { Board, Card, DeckEntry } from '$lib/types';
	import { decks } from '$lib/decks.svelte';
	import ManaCost from './ManaCost.svelte';

	let {
		title,
		board,
		entries,
		onselect,
		showMove = true
	}: {
		title: string;
		board: Board;
		entries: DeckEntry[];
		onselect: (c: Card) => void;
		showMove?: boolean;
	} = $props();

	const TYPE_ORDER = [
		'Creature',
		'Planeswalker',
		'Instant',
		'Sorcery',
		'Artifact',
		'Enchantment',
		'Battle',
		'Land'
	];

	function groupOf(typeLine: string | null | undefined): string {
		const tl = typeLine ?? '';
		for (const g of TYPE_ORDER) if (tl.includes(g)) return g;
		return 'Other';
	}

	// entries -> ordered groups of { label, items, count }
	const grouped = $derived.by(() => {
		const map = new Map<string, DeckEntry[]>();
		for (const e of entries) {
			const g = groupOf(e.card.type_line);
			(map.get(g) ?? map.set(g, []).get(g)!).push(e);
		}
		const order = [...TYPE_ORDER, 'Other'];
		return order
			.filter((g) => map.has(g))
			.map((label) => {
				const items = map
					.get(label)!
					.sort((a, b) => (a.card.cmc ?? 0) - (b.card.cmc ?? 0) || a.card.name.localeCompare(b.card.name));
				return { label, items, count: items.reduce((s, e) => s + e.qty, 0) };
			});
	});

	const total = $derived(entries.reduce((s, e) => s + e.qty, 0));
	const other = $derived<Board>(board === 'main' ? 'side' : 'main');

	function move(e: DeckEntry) {
		// add to the other board, remove from this one
		const there = decks.currentQty(e.card.id, other);
		decks.setQty(e.card.id, other, there + e.qty);
		decks.setQty(e.card.id, board, 0);
	}
</script>

<section class="board">
	<header class="bhead">
		<h3>{title}</h3>
		<span class="count">{total}</span>
	</header>

	{#if entries.length === 0}
		<p class="empty">Empty. Add cards from the browser.</p>
	{/if}

	{#each grouped as g (g.label)}
		<div class="grp">
			<div class="glabel">{g.label} · {g.count}</div>
			{#each g.items as e (e.card.id)}
				<div class="row">
					<div class="stepper">
						<button onclick={() => decks.setQty(e.card.id, board, e.qty - 1)} aria-label="Remove one">−</button>
						<span class="qty">{e.qty}</span>
						<button onclick={() => decks.setQty(e.card.id, board, e.qty + 1)} aria-label="Add one">+</button>
					</div>
					<button class="name" onclick={() => onselect(e.card)} title={e.card.name}>{e.card.name}</button>
					<span class="cost"><ManaCost cost={e.card.mana_cost} /></span>
					{#if showMove}
						<button class="move" onclick={() => move(e)} title={`Move to ${other}`}>⇄</button>
					{/if}
				</div>
			{/each}
		</div>
	{/each}
</section>

<style>
	.board {
		background: #141414;
		border: 1px solid #262626;
		border-radius: 10px;
		padding: 0.75rem 0.85rem;
	}
	.bhead {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
		margin-bottom: 0.4rem;
	}
	.bhead h3 {
		margin: 0;
		font-size: 1rem;
	}
	.count {
		color: #888;
		font-variant-numeric: tabular-nums;
	}
	.empty {
		color: #777;
		font-size: 0.85rem;
	}
	.grp {
		margin-bottom: 0.6rem;
	}
	.glabel {
		font-size: 0.7rem;
		text-transform: uppercase;
		letter-spacing: 0.04em;
		color: #7d7d7d;
		margin: 0.35rem 0 0.2rem;
	}
	.row {
		display: grid;
		grid-template-columns: auto 1fr auto auto;
		align-items: center;
		gap: 0.5rem;
		padding: 0.12rem 0;
	}
	.stepper {
		display: inline-flex;
		align-items: center;
		gap: 0.15rem;
	}
	.stepper button {
		width: 20px;
		height: 20px;
		border-radius: 4px;
		border: 1px solid #3a3a3a;
		background: #1c1c1c;
		color: #ccc;
		cursor: pointer;
		line-height: 1;
		font-size: 0.9rem;
	}
	.stepper button:hover {
		border-color: var(--accent);
		color: #fff;
	}
	.qty {
		min-width: 1.2rem;
		text-align: center;
		font-variant-numeric: tabular-nums;
		font-size: 0.85rem;
	}
	.name {
		background: none;
		border: none;
		color: #ddd;
		text-align: left;
		cursor: pointer;
		padding: 0;
		font-size: 0.86rem;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.name:hover {
		color: var(--accent);
	}
	.cost {
		white-space: nowrap;
	}
	.move {
		background: none;
		border: none;
		color: #666;
		cursor: pointer;
		font-size: 0.9rem;
	}
	.move:hover {
		color: #fff;
	}
</style>
