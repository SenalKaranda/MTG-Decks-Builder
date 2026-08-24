<script lang="ts">
	import { parseMana } from '$lib/mana';

	let { cost }: { cost?: string | null } = $props();
	const syms = $derived(parseMana(cost));

	function cls(sym: string): string {
		let s = sym.toLowerCase();
		if (s === 't') return 'ms-tap';
		if (s === 'q') return 'ms-untap';
		// hybrid/phyrexian: "W/U" -> wu, "W/P" -> wp, "2/W" -> 2w
		s = s.replace(/\//g, '');
		return `ms-${s}`;
	}
</script>

{#each syms as s, i (i)}
	<i class="ms {cls(s)} ms-cost ms-shadow"></i>
{/each}

<style>
	i {
		font-size: 0.95em;
		margin-left: 1px;
	}
</style>
