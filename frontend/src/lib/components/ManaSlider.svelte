<script lang="ts">
	import { search } from '$lib/search.svelte';

	const MAX = 16; // top of the slider; the max thumb here means "no upper bound"

	const lo = $derived(search.cmcMin ?? 0);
	const hi = $derived(search.cmcMax ?? MAX);
	const loPct = $derived((lo / MAX) * 100);
	const hiPct = $derived((hi / MAX) * 100);
	const label = $derived(
		lo === 0 && hi >= MAX ? 'Any' : `${lo}–${hi >= MAX ? MAX + '+' : hi}`
	);

	let timer: ReturnType<typeof setTimeout> | undefined;
	function run() {
		clearTimeout(timer);
		timer = setTimeout(() => search.run(true), 250);
	}

	function onLo(e: Event) {
		let v = Number((e.currentTarget as HTMLInputElement).value);
		if (v > hi) v = hi;
		search.cmcMin = v <= 0 ? null : v; // 0 => no lower bound
		run();
	}
	function onHi(e: Event) {
		let v = Number((e.currentTarget as HTMLInputElement).value);
		if (v < lo) v = lo;
		search.cmcMax = v >= MAX ? null : v; // top => no upper bound
		run();
	}
</script>

<div class="mv">
	<div class="slider">
		<div class="rail"></div>
		<div class="fill" style="left:{loPct}%; right:{100 - hiPct}%"></div>
		<input class="thumb lo" type="range" min="0" max={MAX} step="1" value={lo} oninput={onLo} aria-label="Minimum mana value" />
		<input class="thumb hi" type="range" min="0" max={MAX} step="1" value={hi} oninput={onHi} aria-label="Maximum mana value" />
	</div>
	<span class="val">{label}</span>
</div>

<style>
	.mv {
		display: inline-flex;
		align-items: center;
		gap: 0.5rem;
	}
	.slider {
		position: relative;
		width: 130px;
		height: 24px;
	}
	.rail,
	.fill {
		position: absolute;
		top: 50%;
		transform: translateY(-50%);
		height: 4px;
		border-radius: 2px;
	}
	.rail {
		left: 0;
		right: 0;
		background: #333;
	}
	.fill {
		background: var(--accent);
	}
	input[type='range'] {
		position: absolute;
		top: 0;
		left: 0;
		width: 100%;
		height: 24px;
		margin: 0;
		background: none;
		-webkit-appearance: none;
		appearance: none;
		pointer-events: none; /* only the thumbs are interactive */
	}
	/* lo thumb sits above so it stays grabbable when the two meet */
	.thumb.lo {
		z-index: 2;
	}
	input[type='range']::-webkit-slider-thumb {
		-webkit-appearance: none;
		appearance: none;
		pointer-events: auto;
		width: 14px;
		height: 14px;
		border-radius: 50%;
		background: var(--accent);
		border: 2px solid #111;
		cursor: pointer;
	}
	input[type='range']::-moz-range-thumb {
		pointer-events: auto;
		width: 14px;
		height: 14px;
		border-radius: 50%;
		background: var(--accent);
		border: 2px solid #111;
		cursor: pointer;
	}
	.val {
		font-size: 0.78rem;
		color: #ccc;
		min-width: 2.6rem;
		font-variant-numeric: tabular-nums;
	}
</style>
