<script lang="ts">
	import { KEYRUNE_SETS } from '$lib/keyruneCodes';

	let { code }: { code: string } = $props();
	const lc = $derived((code ?? '').toLowerCase());
	const supported = $derived(KEYRUNE_SETS.has(lc));
</script>

{#if supported}
	<i class="ss ss-{lc}"></i>
{:else}
	<span class="fallback" title={code}>◆</span>
{/if}

<style>
	.fallback {
		display: inline-block;
		font-size: 0.85em;
		opacity: 0.5;
	}
</style>
