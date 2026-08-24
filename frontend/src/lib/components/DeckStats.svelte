<script lang="ts">
	import type { AnalysisResult } from '$lib/types';

	let { analysis }: { analysis: AnalysisResult | null } = $props();

	const a = $derived(analysis);
	const maxCurve = $derived(Math.max(1, ...(a?.curve.map((b) => b.count) ?? [1])));
	const maxColor = $derived(Math.max(1, ...(a?.colors.map((c) => c.count) ?? [1])));
	const maxType = $derived(Math.max(1, ...(a?.types.map((t) => t.count) ?? [1])));
	const maxRar = $derived(Math.max(1, ...(a?.rarities.map((r) => r.count) ?? [1])));
	const maxLand = $derived(Math.max(1, ...(a?.opening_hand.lands.map((l) => l.p_exact) ?? [1])));

	// keepable opening hand = 2–4 lands
	const keepable = $derived(
		Math.round(
			100 *
				(a?.opening_hand.lands
					.filter((l) => l.k >= 2 && l.k <= 4)
					.reduce((s, l) => s + l.p_exact, 0) ?? 0)
		)
	);

	const COLOR_FILL: Record<string, string> = {
		W: '#f4e8c1',
		U: '#9fd0f0',
		B: '#9a8f96',
		R: '#f09a7e',
		G: '#86c79a'
	};
	const RARITY_FILL: Record<string, string> = {
		common: '#9a9a9a',
		uncommon: '#aab8c6',
		rare: '#c7a44e',
		mythic: '#e2531d',
		special: '#b56cd1',
		bonus: '#b56cd1'
	};

	function bw(v: number, max: number): string {
		return `${Math.max(v > 0 ? 4 : 0, (v / max) * 100)}%`;
	}
	function bh(v: number, max: number): string {
		return `${v > 0 ? Math.max(3, (v / max) * 74) : 0}px`;
	}
</script>

{#if !a || a.main_count === 0}
	<p class="muted">Add cards to see deck stats.</p>
{:else}
	<div class="stats">
		<div class="summary">
			<span><strong>{a.main_count}</strong> cards</span>
			<span><strong>{a.nonland_count}</strong> spells</span>
			<span><strong>{a.land_count}</strong> lands</span>
		</div>

		<section>
			<h4>Mana curve</h4>
			<div class="curve">
				{#each a.curve as b (b.cmc)}
					<div class="cbar">
						<span class="cval">{b.count || ''}</span>
						<div class="cfill" style="height:{bh(b.count, maxCurve)}"></div>
						<span class="clabel">{b.cmc === 7 ? '7+' : b.cmc}</span>
					</div>
				{/each}
			</div>
		</section>

		<section>
			<h4>Colors</h4>
			{#each a.colors as c (c.color)}
				{#if c.count > 0}
					<div class="hrow">
						<i class="ms ms-{c.color.toLowerCase()} ms-cost"></i>
						<div class="htrack">
							<div class="hfill" style="width:{bw(c.count, maxColor)};background:{COLOR_FILL[c.color]}"></div>
						</div>
						<span class="hval">{c.count}</span>
					</div>
				{/if}
			{/each}
			{#if a.colors.every((c) => c.count === 0)}<p class="muted small">Colorless</p>{/if}
		</section>

		<section>
			<h4>Types</h4>
			{#each a.types as t (t.type)}
				<div class="hrow">
					<span class="hlabel">{t.type}</span>
					<div class="htrack">
						<div class="hfill type" style="width:{bw(t.count, maxType)}"></div>
					</div>
					<span class="hval">{t.count}</span>
				</div>
			{/each}
		</section>

		<section>
			<h4>Rarity</h4>
			{#each a.rarities as r (r.rarity)}
				<div class="hrow">
					<span class="hlabel cap">{r.rarity}</span>
					<div class="htrack">
						<div class="hfill" style="width:{bw(r.count, maxRar)};background:{RARITY_FILL[r.rarity] ?? '#888'}"></div>
					</div>
					<span class="hval">{r.count}</span>
				</div>
			{/each}
		</section>

		<section>
			<h4>Opening hand</h4>
			<div class="ohstat">
				<span>Expected lands</span><strong>{a.opening_hand.expected_lands}</strong>
			</div>
			<div class="ohstat">
				<span>Keepable (2–4 lands)</span><strong>{keepable}%</strong>
			</div>
			{#if a.opening_hand.lands.length}
				<div class="ohbars" title="Probability of exactly k lands in the opening 7">
					{#each a.opening_hand.lands as l (l.k)}
						<div class="ohbar">
							<div class="ohfill" style="height:{bh(l.p_exact, maxLand)}"></div>
							<span class="ohk">{l.k}</span>
						</div>
					{/each}
				</div>
			{/if}
		</section>

		<section class="pricerow">
			<h4>Deck price</h4>
			<div class="price">
				<strong>${a.price.usd.toFixed(2)}</strong>
				{#if a.price.missing}<span class="muted small">· {a.price.missing} no price</span>{/if}
			</div>
		</section>
	</div>
{/if}

<style>
	.muted {
		color: #888;
	}
	.small {
		font-size: 0.8rem;
	}
	.stats {
		display: flex;
		flex-direction: column;
		gap: 1rem;
	}
	.summary {
		display: flex;
		gap: 0.9rem;
		font-size: 0.85rem;
		color: #aaa;
		flex-wrap: wrap;
	}
	.summary strong {
		color: #fff;
	}
	h4 {
		margin: 0 0 0.5rem;
		font-size: 0.72rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: #8a8a8a;
	}
	/* Mana curve — vertical bars */
	.curve {
		display: flex;
		align-items: flex-end;
		justify-content: space-between;
		gap: 4px;
		height: 96px;
	}
	.cbar {
		flex: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: flex-end;
		gap: 2px;
	}
	.cval {
		font-size: 0.68rem;
		color: #999;
		height: 0.8rem;
	}
	.cfill {
		width: 100%;
		background: linear-gradient(180deg, var(--accent), #9c7320);
		border-radius: 3px 3px 0 0;
	}
	.clabel {
		font-size: 0.7rem;
		color: #888;
	}
	/* Horizontal bars (colors/types/rarity) */
	.hrow {
		display: grid;
		grid-template-columns: 64px 1fr 1.6rem;
		align-items: center;
		gap: 0.5rem;
		margin: 0.2rem 0;
	}
	.hrow :global(.ms) {
		font-size: 1.05rem;
		justify-self: end;
	}
	.hlabel {
		font-size: 0.78rem;
		color: #bbb;
		white-space: nowrap;
		overflow: hidden;
		text-overflow: ellipsis;
	}
	.cap {
		text-transform: capitalize;
	}
	.htrack {
		background: #222;
		border-radius: 4px;
		height: 12px;
		overflow: hidden;
	}
	.hfill {
		height: 100%;
		border-radius: 4px;
	}
	.hfill.type {
		background: #6f7fb0;
	}
	.hval {
		font-size: 0.76rem;
		color: #aaa;
		text-align: right;
		font-variant-numeric: tabular-nums;
	}
	/* Opening hand */
	.ohstat {
		display: flex;
		justify-content: space-between;
		font-size: 0.82rem;
		color: #bbb;
		margin: 0.15rem 0;
	}
	.ohstat strong {
		color: #fff;
	}
	.ohbars {
		display: flex;
		align-items: flex-end;
		gap: 3px;
		height: 60px;
		margin-top: 0.5rem;
	}
	.ohbar {
		flex: 1;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: flex-end;
		gap: 2px;
	}
	.ohfill {
		width: 100%;
		background: #4a7a9c;
		border-radius: 2px 2px 0 0;
	}
	.ohk {
		font-size: 0.62rem;
		color: #888;
	}
	.pricerow {
		display: flex;
		align-items: baseline;
		justify-content: space-between;
	}
	.pricerow h4 {
		margin: 0;
	}
	.price strong {
		color: #6fdc8c;
		font-size: 1.05rem;
	}
</style>
