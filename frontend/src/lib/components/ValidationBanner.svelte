<script lang="ts">
	import type { ValidationResult } from '$lib/types';

	let { validation, enforce }: { validation: ValidationResult | null; enforce: boolean } = $props();
	const issues = $derived(validation?.issues ?? []);
</script>

{#if validation && validation.format !== 'freeform'}
	{#if validation.ok}
		<div class="banner ok">
			<span class="dot"></span> Legal in {validation.format}
		</div>
	{:else}
		<div class="banner {enforce ? 'err' : 'warn'}">
			<div class="head">
				<span class="dot"></span>
				<strong>{issues.length} issue{issues.length === 1 ? '' : 's'}</strong>
				<span class="fmt">· {validation.format}{enforce ? '' : ' · not enforced'}</span>
			</div>
			<ul>
				{#each issues as i, n (n)}
					<li>{i.message}</li>
				{/each}
			</ul>
		</div>
	{/if}
{/if}

<style>
	.banner {
		border-radius: 8px;
		padding: 0.6rem 0.85rem;
		font-size: 0.85rem;
		border: 1px solid;
	}
	.dot {
		display: inline-block;
		width: 8px;
		height: 8px;
		border-radius: 50%;
		margin-right: 0.35rem;
	}
	.ok {
		background: #16361f;
		color: #6fdc8c;
		border-color: #1f5130;
	}
	.ok .dot {
		background: #6fdc8c;
	}
	.err {
		background: #3a1717;
		color: #f0a0a0;
		border-color: #5a2020;
	}
	.err .dot {
		background: #f06060;
	}
	.warn {
		background: #2c2616;
		color: #d9c98a;
		border-color: #4a3f1f;
	}
	.warn .dot {
		background: #d9b85a;
	}
	.head {
		display: flex;
		align-items: center;
		gap: 0.3rem;
	}
	.fmt {
		color: inherit;
		opacity: 0.7;
		text-transform: capitalize;
	}
	ul {
		margin: 0.4rem 0 0;
		padding-left: 1.4rem;
	}
	li {
		margin: 0.1rem 0;
	}
</style>
