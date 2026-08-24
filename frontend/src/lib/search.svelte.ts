// Reactive search state (Svelte 5 runes). A single store holds the free-text
// query box, the structured filters, and the result set. Both inputs compile
// down to ONE query string sent to the backend, so they share its compiler.
import { searchCards } from './api';
import type { Card } from './types';

export type ColorMode = ':' | '=' | '<=';
export const ALL_COLORS = ['W', 'U', 'B', 'R', 'G', 'C'] as const;
export const ALL_RARITIES = ['common', 'uncommon', 'rare', 'mythic'] as const;

// key = mana-font icon suffix (ms-creature, ms-instant, …) and the `t:` value.
export const ALL_TYPES = [
	{ key: 'creature', label: 'Creature' },
	{ key: 'instant', label: 'Instant' },
	{ key: 'sorcery', label: 'Sorcery' },
	{ key: 'artifact', label: 'Artifact' },
	{ key: 'enchantment', label: 'Enchantment' },
	{ key: 'planeswalker', label: 'Planeswalker' },
	{ key: 'land', label: 'Land' },
	{ key: 'battle', label: 'Battle' }
] as const;
export const FORMATS = [
	'standard',
	'pioneer',
	'modern',
	'legacy',
	'vintage',
	'pauper'
] as const;

class SearchState {
	// free-text query box (accepts raw Scryfall-style syntax)
	freeText = $state('');

	// structured filters
	colors = $state<Set<string>>(new Set());
	colorMode = $state<ColorMode>(':');
	types = $state<Set<string>>(new Set());
	cmcMin = $state<number | null>(null);
	cmcMax = $state<number | null>(null);
	priceMin = $state<number | null>(null);
	priceMax = $state<number | null>(null);
	rarities = $state<Set<string>>(new Set());
	setCode = $state('');
	format = $state('');
	// finish: 'single' = nonfoil-available, 'foil' = foil-available, 'any' = no filter
	cardKind = $state<'any' | 'single' | 'foil'>('any');
	// face count: '1' = single-faced, '2' = multi-faced, 'any' = no filter
	faceCount = $state<'any' | '1' | '2'>('any');
	// art / frame treatment filters (each 'any' = no filter)
	artKind = $state<'any' | 'half' | 'full'>('any');
	borderKind = $state<'any' | 'bordered' | 'borderless'>('any');
	textKind = $state<'any' | 'text' | 'textless'>('any');

	// how selected filter groups combine: 'and' = match all, 'or' = match any
	matchMode = $state<'and' | 'or'>('and');

	// view options
	unique = $state<'cards' | 'prints'>('cards');
	sort = $state('name');
	columns = $state(8); // grid columns
	rows = $state(8); // grid rows per page
	page = $state(1);

	// results
	cards = $state<Card[]>([]);
	total = $state(0);
	loading = $state(false);
	error = $state<string | null>(null);

	// A page holds columns × rows cards.
	readonly pageSize = $derived(this.columns * this.rows);

	// Compile structured filters + free text into the backend query string.
	readonly query = $derived(this.buildQuery());

	readonly pageCount = $derived(
		this.total === 0 ? 0 : Math.ceil(this.total / this.pageSize)
	);

	private buildQuery(): string {
		// Each entry is one self-contained filter group (already parenthesized if
		// it has an internal `or`). The match mode decides how the groups combine.
		const groups: string[] = [];
		if (this.colors.size) {
			const letters = ALL_COLORS.filter((c) => this.colors.has(c))
				.join('')
				.toLowerCase();
			groups.push(`c${this.colorMode}${letters}`);
		}
		if (this.types.size) {
			const ts = [...this.types].map((t) => `t:${t}`).join(' or ');
			groups.push(this.types.size > 1 ? `(${ts})` : ts);
		}
		const mv: string[] = [];
		if (this.cmcMin != null) mv.push(`cmc>=${this.cmcMin}`);
		if (this.cmcMax != null) mv.push(`cmc<=${this.cmcMax}`);
		if (mv.length) groups.push(mv.length > 1 ? `(${mv.join(' ')})` : mv[0]);
		// Price follows the active finish filter: foil prices when CARD = Foils.
		const priceField = this.cardKind === 'foil' ? 'usdfoil' : 'usd';
		const price: string[] = [];
		if (this.priceMin != null) price.push(`${priceField}>=${this.priceMin}`);
		if (this.priceMax != null) price.push(`${priceField}<=${this.priceMax}`);
		if (price.length) groups.push(price.length > 1 ? `(${price.join(' ')})` : price[0]);
		if (this.rarities.size) {
			const rs = [...this.rarities].map((r) => `r:${r}`).join(' or ');
			groups.push(this.rarities.size > 1 ? `(${rs})` : rs);
		}
		if (this.setCode.trim()) groups.push(`s:${this.setCode.trim()}`);
		if (this.format) groups.push(`f:${this.format}`);
		if (this.cardKind === 'single') groups.push('is:nonfoil');
		else if (this.cardKind === 'foil') groups.push('is:foil');
		if (this.faceCount === '1') groups.push('is:1face');
		else if (this.faceCount === '2') groups.push('is:2face');
		if (this.artKind === 'full') groups.push('is:fullart');
		else if (this.artKind === 'half') groups.push('is:halfart');
		if (this.borderKind === 'borderless') groups.push('is:borderless');
		else if (this.borderKind === 'bordered') groups.push('is:bordered');
		if (this.textKind === 'textless') groups.push('is:textless');
		else if (this.textKind === 'text') groups.push('is:hastext');

		let combined = '';
		if (groups.length === 1) {
			combined = groups[0];
		} else if (groups.length > 1) {
			// In OR mode wrap each group and the whole, so free text (always ANDed)
			// and the parser precedence (AND binds tighter than OR) stay correct.
			combined =
				this.matchMode === 'or'
					? `(${groups.map((g) => `(${g})`).join(' or ')})`
					: groups.join(' ');
		}
		const free = this.freeText.trim();
		return [free, combined].filter(Boolean).join(' ');
	}

	setMatchMode(m: 'and' | 'or') {
		this.matchMode = m;
		this.run(true);
	}

	setUnique(u: 'cards' | 'prints') {
		this.unique = u;
		this.run(true);
	}

	setColumns(n: number) {
		this.columns = n;
		this.run(true);
	}

	setRows(n: number) {
		this.rows = n;
		this.run(true);
	}

	// Segmented filters toggle off when the active option is clicked again.
	setCardKind(k: 'single' | 'foil') {
		this.cardKind = this.cardKind === k ? 'any' : k;
		this.run(true);
	}

	setFaceCount(f: '1' | '2') {
		this.faceCount = this.faceCount === f ? 'any' : f;
		this.run(true);
	}

	setArtKind(k: 'half' | 'full') {
		this.artKind = this.artKind === k ? 'any' : k;
		this.run(true);
	}

	setBorderKind(k: 'bordered' | 'borderless') {
		this.borderKind = this.borderKind === k ? 'any' : k;
		this.run(true);
	}

	setTextKind(k: 'text' | 'textless') {
		this.textKind = this.textKind === k ? 'any' : k;
		this.run(true);
	}

	toggleColor(c: string) {
		if (this.colors.has(c)) this.colors.delete(c);
		else this.colors.add(c);
		this.colors = new Set(this.colors); // reassign for reactivity
		this.run(true);
	}

	toggleRarity(r: string) {
		if (this.rarities.has(r)) this.rarities.delete(r);
		else this.rarities.add(r);
		this.rarities = new Set(this.rarities);
		this.run(true);
	}

	toggleType(t: string) {
		if (this.types.has(t)) this.types.delete(t);
		else this.types.add(t);
		this.types = new Set(this.types);
		this.run(true);
	}

	reset() {
		this.freeText = '';
		this.colors = new Set();
		this.colorMode = ':';
		this.types = new Set();
		this.cmcMin = null;
		this.cmcMax = null;
		this.priceMin = null;
		this.priceMax = null;
		this.rarities = new Set();
		this.setCode = '';
		this.format = '';
		this.cardKind = 'any';
		this.faceCount = 'any';
		this.artKind = 'any';
		this.borderKind = 'any';
		this.textKind = 'any';
		this.matchMode = 'and';
		this.run(true);
	}

	async run(resetPage = false) {
		if (resetPage) this.page = 1;
		this.loading = true;
		this.error = null;
		const sent = this.query;
		try {
			const res = await searchCards({
				q: sent,
				page: this.page,
				page_size: this.pageSize,
				sort: this.sort,
				unique: this.unique
			});
			// Ignore stale responses if the query changed while in flight.
			if (sent !== this.query && resetPage) return;
			this.cards = res.cards;
			this.total = res.total;
		} catch (e) {
			this.error = e instanceof Error ? e.message : String(e);
			this.cards = [];
			this.total = 0;
		} finally {
			this.loading = false;
		}
	}

	goToPage(p: number) {
		if (p < 1 || (this.pageCount && p > this.pageCount)) return;
		this.page = p;
		this.run(false);
	}
}

export const search = new SearchState();
