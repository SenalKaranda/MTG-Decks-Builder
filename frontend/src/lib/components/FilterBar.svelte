<script lang="ts">
	import {
		search,
		ALL_COLORS,
		ALL_RARITIES,
		ALL_TYPES,
		type ColorMode
	} from '$lib/search.svelte';
	import SetPicker from './SetPicker.svelte';
	import ManaSlider from './ManaSlider.svelte';

	const COLOR_NAMES: Record<string, string> = {
		W: 'White',
		U: 'Blue',
		B: 'Black',
		R: 'Red',
		G: 'Green',
		C: 'Colorless'
	};

	function setColorMode(m: ColorMode) {
		search.colorMode = m;
		if (search.colors.size) search.run(true);
	}
</script>

<!-- Filters, ordered alphabetically by label. -->
<div class="filters">
	<!-- Art -->
	<div class="group">
		<span class="label">Art</span>
		<div class="seg">
			<button class="segbtn" class:on={search.artKind === 'half'} onclick={() => search.setArtKind('half')} title="Normal-frame art">Half</button>
			<button class="segbtn" class:on={search.artKind === 'full'} onclick={() => search.setArtKind('full')} title="Full-art cards">Full</button>
		</div>
	</div>

	<!-- Border -->
	<div class="group">
		<span class="label">Border</span>
		<div class="seg">
			<button class="segbtn" class:on={search.borderKind === 'bordered'} onclick={() => search.setBorderKind('bordered')} title="Cards with a normal border">Bordered</button>
			<button class="segbtn" class:on={search.borderKind === 'borderless'} onclick={() => search.setBorderKind('borderless')} title="Borderless cards">Borderless</button>
		</div>
	</div>

	<!-- Card -->
	<div class="group">
		<span class="label">Card</span>
		<div class="seg">
			<button class="segbtn" class:on={search.cardKind === 'single'} onclick={() => search.setCardKind('single')} title="Cards available non-foil">Singles</button>
			<button class="segbtn" class:on={search.cardKind === 'foil'} onclick={() => search.setCardKind('foil')} title="Cards available in foil">Foils</button>
		</div>
	</div>

	<!-- Colors -->
	<div class="group">
		<span class="label">Colors</span>
		<div class="pips">
			{#each ALL_COLORS as c (c)}
				<button class="pip" class:on={search.colors.has(c)} title={COLOR_NAMES[c]} aria-pressed={search.colors.has(c)} onclick={() => search.toggleColor(c)}>
					<i class="ms ms-{c.toLowerCase()} ms-cost"></i>
				</button>
			{/each}
		</div>
		<select class="mode" value={search.colorMode} onchange={(e) => setColorMode(e.currentTarget.value as ColorMode)} title="How to match colors">
			<option value=":">contains</option>
			<option value="=">exactly</option>
			<option value="<=">at most</option>
		</select>
	</div>

	<!-- Faces -->
	<div class="group">
		<span class="label">Faces</span>
		<div class="seg">
			<button class="segbtn" class:on={search.faceCount === '1'} onclick={() => search.setFaceCount('1')} title="Single-faced cards">1-Face</button>
			<button class="segbtn" class:on={search.faceCount === '2'} onclick={() => search.setFaceCount('2')} title="Double-faced / split cards">2-Face</button>
		</div>
	</div>

	<!-- Format -->
	<div class="group">
		<span class="label">Format</span>
		<select bind:value={search.format} onchange={() => search.run(true)}>
			<option value="">any</option>
			{#each ['standard', 'pioneer', 'modern', 'legacy', 'vintage', 'pauper'] as f (f)}
				<option value={f}>{f}</option>
			{/each}
		</select>
	</div>

	<!-- Force a line break: Mana value + Match start the next row, before Prints. -->
	<span class="break"></span>

	<!-- Mana value -->
	<div class="group">
		<span class="label">Mana value</span>
		<ManaSlider />
	</div>

	<!-- Match -->
	<div class="group">
		<span class="label">Match</span>
		<div class="seg">
			<button class="segbtn" class:on={search.matchMode === 'and'} onclick={() => search.setMatchMode('and')} title="Match ALL selected filters">AND</button>
			<button class="segbtn" class:on={search.matchMode === 'or'} onclick={() => search.setMatchMode('or')} title="Match ANY selected filter">OR</button>
		</div>
	</div>

	<!-- Price -->
	<div class="group" title={search.cardKind === 'foil' ? 'Filtering by foil price' : 'Filtering by non-foil price'}>
		<span class="label">Price{search.cardKind === 'foil' ? ' · foil' : ''}</span>
		<span class="dollar">$</span>
		<input class="num" type="number" min="0" step="1" placeholder="min" bind:value={search.priceMin} onchange={() => search.run(true)} />
		<span class="dash">–</span>
		<input class="num" type="number" min="0" step="1" placeholder="max" bind:value={search.priceMax} onchange={() => search.run(true)} />
	</div>

	<!-- Prints -->
	<div class="group">
		<span class="label">Prints</span>
		<div class="seg">
			<button class="segbtn" class:on={search.unique === 'cards'} onclick={() => search.setUnique('cards')} title="One row per card">Unique</button>
			<button class="segbtn" class:on={search.unique === 'prints'} onclick={() => search.setUnique('prints')} title="Every printing">All Prints</button>
		</div>
	</div>

	<!-- Rarity -->
	<div class="group">
		<span class="label">Rarity</span>
		<div class="chips">
			{#each ALL_RARITIES as r (r)}
				<button class="chip rarity {r}" class:on={search.rarities.has(r)} aria-pressed={search.rarities.has(r)} onclick={() => search.toggleRarity(r)}>{r}</button>
			{/each}
		</div>
	</div>

	<!-- Force Set + Types onto the last row. -->
	<span class="break"></span>

	<!-- Set -->
	<div class="group">
		<span class="label">Set</span>
		<SetPicker />
	</div>

	<!-- Text -->
	<div class="group">
		<span class="label">Text</span>
		<div class="seg">
			<button class="segbtn" class:on={search.textKind === 'text'} onclick={() => search.setTextKind('text')} title="Cards with rules text">Text</button>
			<button class="segbtn" class:on={search.textKind === 'textless'} onclick={() => search.setTextKind('textless')} title="Textless cards">Textless</button>
		</div>
	</div>

	<!-- Types -->
	<div class="group">
		<span class="label">Types</span>
		<div class="chips">
			{#each ALL_TYPES as t (t.key)}
				<button class="chip type" class:on={search.types.has(t.key)} title={t.label} aria-pressed={search.types.has(t.key)} onclick={() => search.toggleType(t.key)}>
					<i class="ms ms-{t.key}"></i>
					<span class="tlabel">{t.label}</span>
				</button>
			{/each}
		</div>
	</div>

	<button class="reset" onclick={() => search.reset()}>Reset</button>
</div>

<style>
	.filters {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.55rem 1.1rem;
		padding: 0.7rem 0;
	}
	.group {
		display: flex;
		align-items: center;
		gap: 0.4rem;
		height: 30px;
	}
	.label {
		font-size: 0.66rem;
		text-transform: uppercase;
		letter-spacing: 0.05em;
		color: #7d7d7d;
		white-space: nowrap;
	}
	/* zero-height full-width item that forces the following groups onto a new row */
	.break {
		flex-basis: 100%;
		height: 0;
	}

	/* Segmented toggles (Card / Faces / Match / Prints) */
	.seg {
		display: inline-flex;
		border: 1px solid #3a3a3a;
		border-radius: 999px;
		overflow: hidden;
	}
	.segbtn {
		background: #161616;
		border: none;
		color: #bbb;
		cursor: pointer;
		font-size: 0.72rem;
		font-weight: 700;
		letter-spacing: 0.03em;
		padding: 0.28rem 0.62rem;
	}
	.segbtn + .segbtn {
		border-left: 1px solid #3a3a3a;
	}
	.segbtn:hover {
		color: #fff;
	}
	.segbtn.on {
		background: var(--accent);
		color: #111;
	}

	/* Color pips */
	.pips {
		display: flex;
		gap: 0.25rem;
	}
	.pip {
		background: none;
		border: none;
		padding: 0;
		cursor: pointer;
		border-radius: 50%;
		line-height: 0;
		filter: grayscale(0.65) brightness(0.8);
		opacity: 0.7;
		transition:
			transform 0.08s ease,
			filter 0.08s ease,
			opacity 0.08s ease;
	}
	.pip :global(.ms-cost) {
		font-size: 1.4rem;
	}
	.pip:hover {
		transform: translateY(-1px);
		opacity: 1;
	}
	.pip.on {
		filter: none;
		opacity: 1;
		box-shadow: 0 0 0 2px var(--accent);
	}

	/* Chips (Rarity / Types) */
	.chips {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem;
	}
	.chip {
		display: inline-flex;
		align-items: center;
		gap: 0.32rem;
		padding: 0.26rem 0.55rem;
		border-radius: 999px;
		border: 1px solid #3a3a3a;
		background: #161616;
		color: #bbb;
		font-size: 0.78rem;
		cursor: pointer;
		text-transform: capitalize;
		white-space: nowrap;
	}
	.chip:hover {
		border-color: #5a5a5a;
	}
	.type :global(.ms) {
		font-size: 0.95rem;
	}
	.type.on {
		background: var(--accent);
		color: #111;
		border-color: var(--accent);
	}
	.rarity.common {
		--rc: #9a9a9a;
	}
	.rarity.uncommon {
		--rc: #aab8c6;
	}
	.rarity.rare {
		--rc: #c7a44e;
	}
	.rarity.mythic {
		--rc: #e2531d;
	}
	.rarity {
		border-color: color-mix(in srgb, var(--rc) 55%, #3a3a3a);
		color: var(--rc);
	}
	.rarity.on {
		background: var(--rc);
		color: #141414;
		border-color: var(--rc);
		font-weight: 600;
	}

	input,
	select {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.32rem 0.5rem;
		font-size: 0.82rem;
	}
	.num {
		width: 56px;
	}
	.dollar {
		color: #888;
		font-size: 0.82rem;
	}
	.dash {
		color: #666;
	}

	.reset {
		margin-left: auto;
		background: transparent;
		border: 1px solid #3a3a3a;
		color: #bbb;
		border-radius: 6px;
		padding: 0.34rem 0.8rem;
		cursor: pointer;
		font-size: 0.82rem;
	}
	.reset:hover {
		border-color: var(--accent);
		color: #fff;
	}
</style>
