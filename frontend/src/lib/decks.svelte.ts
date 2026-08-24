// Reactive deck state: the deck list, the active deck being edited, and its
// live validation. The active deck id is persisted so "add to deck" works from
// the browse page across reloads.
import { browser } from '$app/environment';
import * as api from './api';
import type {
	AnalysisResult,
	Board,
	Card,
	DeckDetail,
	DeckSummary,
	ValidationResult
} from './types';

const ACTIVE_KEY = 'mtgdecks.activeDeckId';

function msg(e: unknown): string {
	return e instanceof Error ? e.message : String(e);
}

class DeckStore {
	decks = $state<DeckSummary[]>([]);
	activeId = $state<number | null>(null);
	active = $state<DeckDetail | null>(null);
	validation = $state<ValidationResult | null>(null);
	analysis = $state<AnalysisResult | null>(null);
	error = $state<string | null>(null);
	busy = $state(false);

	constructor() {
		if (browser) {
			const saved = localStorage.getItem(ACTIVE_KEY);
			if (saved) this.activeId = Number(saved);
		}
	}

	/** Load the deck list and (if set) the active deck. Call once on app start. */
	async init() {
		await this.refreshList();
		if (this.activeId != null) await this.loadActive();
	}

	async refreshList() {
		try {
			this.decks = await api.listDecks();
		} catch (e) {
			this.error = msg(e);
		}
	}

	private persist() {
		if (!browser) return;
		if (this.activeId == null) localStorage.removeItem(ACTIVE_KEY);
		else localStorage.setItem(ACTIVE_KEY, String(this.activeId));
	}

	async create(name: string, format = 'freeform', hasSideboard = true): Promise<DeckDetail> {
		const d = await api.createDeck({ name, format, has_sideboard: hasSideboard });
		await this.refreshList();
		return d;
	}

	async setActive(id: number | null) {
		this.activeId = id;
		this.persist();
		if (id == null) {
			this.active = null;
			this.validation = null;
			this.analysis = null;
			return;
		}
		await this.loadActive();
	}

	async loadActive() {
		if (this.activeId == null) return;
		this.error = null;
		try {
			this.active = await api.getDeck(this.activeId);
			await this.refreshDerived();
		} catch (e) {
			this.error = msg(e);
			this.active = null;
		}
	}

	/** Refresh validation + analysis for the active deck (after any change). */
	private async refreshDerived() {
		if (this.activeId == null) return;
		const [v, a] = await Promise.all([
			api.validateDeck(this.activeId),
			api.analyzeDeck(this.activeId)
		]);
		this.validation = v;
		this.analysis = a;
	}

	currentQty(cardId: string, board: Board): number {
		return this.active?.cards.find((e) => e.card.id === cardId && e.board === board)?.qty ?? 0;
	}

	private apply(detail: DeckDetail) {
		this.active = detail;
		const i = this.decks.findIndex((d) => d.id === detail.id);
		if (i >= 0) this.decks[i] = { ...detail };
	}

	async setQty(cardId: string, board: Board, qty: number) {
		if (this.activeId == null) return;
		this.busy = true;
		this.error = null;
		try {
			const d = await api.setDeckCard(this.activeId, { card_id: cardId, board, qty });
			this.apply(d);
			await this.refreshDerived();
		} catch (e) {
			this.error = msg(e);
		} finally {
			this.busy = false;
		}
	}

	addCard(card: Card, board: Board = 'main', delta = 1) {
		const next = this.currentQty(card.id, board) + delta;
		return this.setQty(card.id, board, Math.max(0, next));
	}

	removeCard(cardId: string, board: Board) {
		return this.setQty(cardId, board, 0);
	}

	async updateMeta(
		patch: Partial<{
			name: string;
			format: string;
			enforce_legality: boolean;
			has_sideboard: boolean;
			notes: string | null;
		}>
	) {
		if (this.activeId == null) return;
		try {
			const d = await api.updateDeck(this.activeId, patch);
			this.apply(d);
			await this.refreshDerived();
		} catch (e) {
			this.error = msg(e);
		}
	}

	async remove(id: number) {
		await api.deleteDeck(id);
		if (this.activeId === id) await this.setActive(null);
		await this.refreshList();
	}

	async importDeck(format: 'text' | 'arena', text: string, name: string, deck_format: string) {
		const res = await api.importDeck({ format, text, name, deck_format });
		await this.refreshList();
		return res;
	}
}

export const decks = new DeckStore();
