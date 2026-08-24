<script lang="ts">
	import { decks } from '$lib/decks.svelte';

	function onchange(e: Event) {
		const v = (e.currentTarget as HTMLSelectElement).value;
		decks.setActive(v ? Number(v) : null);
	}
</script>

<div class="picker" title="Active deck — cards you add go here">
	<span class="ms ms-dfc icon"></span>
	<select value={decks.activeId ?? ''} onchange={onchange}>
		<option value="">— no active deck —</option>
		{#each decks.decks as d (d.id)}
			<option value={d.id}>{d.name} ({d.main_count})</option>
		{/each}
	</select>
</div>

<style>
	.picker {
		display: inline-flex;
		align-items: center;
		gap: 0.35rem;
	}
	.icon {
		color: var(--accent);
		font-size: 1rem;
	}
	select {
		background: #161616;
		border: 1px solid #3a3a3a;
		color: #eee;
		border-radius: 6px;
		padding: 0.3rem 0.5rem;
		font-size: 0.85rem;
		max-width: 200px;
	}
</style>
