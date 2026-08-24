// Tiny typed fetch client for the backend API (proxied at /api in dev).
import type {
	AnalysisResult,
	Board,
	Card,
	DeckDetail,
	DeckSummary,
	ImportResult,
	SearchResponse,
	SetInfo,
	ValidationResult
} from './types';

export interface SearchParams {
	q: string;
	page?: number;
	page_size?: number;
	sort?: string;
	unique?: 'cards' | 'prints';
}

async function handle<T>(res: Response): Promise<T> {
	if (!res.ok) {
		let detail = res.statusText;
		try {
			detail = (await res.json()).detail ?? detail;
		} catch {
			/* ignore */
		}
		throw new Error(detail);
	}
	return res.status === 204 ? (undefined as T) : (res.json() as Promise<T>);
}

function getJSON<T>(url: string): Promise<T> {
	return fetch(url).then((r) => handle<T>(r));
}

function send<T>(method: string, url: string, body?: unknown): Promise<T> {
	return fetch(url, {
		method,
		headers: body !== undefined ? { 'Content-Type': 'application/json' } : undefined,
		body: body !== undefined ? JSON.stringify(body) : undefined
	}).then((r) => handle<T>(r));
}

export function searchCards(params: SearchParams): Promise<SearchResponse> {
	const sp = new URLSearchParams();
	sp.set('q', params.q);
	sp.set('page', String(params.page ?? 1));
	sp.set('page_size', String(params.page_size ?? 60));
	sp.set('sort', params.sort ?? 'name');
	sp.set('unique', params.unique ?? 'cards');
	return getJSON<SearchResponse>(`/api/cards?${sp.toString()}`);
}

export function getCard(id: string): Promise<Card> {
	return getJSON<Card>(`/api/cards/${id}`);
}

export function listSets(): Promise<SetInfo[]> {
	return getJSON<SetInfo[]>('/api/sets');
}

// --- Decks ---------------------------------------------------------------
export function listDecks(): Promise<DeckSummary[]> {
	return getJSON('/api/decks');
}

export function createDeck(body: {
	name: string;
	format?: string;
	enforce_legality?: boolean;
	has_sideboard?: boolean;
	notes?: string | null;
}): Promise<DeckDetail> {
	return send('POST', '/api/decks', body);
}

export function getDeck(id: number): Promise<DeckDetail> {
	return getJSON(`/api/decks/${id}`);
}

export function updateDeck(
	id: number,
	body: Partial<{
		name: string;
		format: string;
		enforce_legality: boolean;
		has_sideboard: boolean;
		notes: string | null;
	}>
): Promise<DeckDetail> {
	return send('PUT', `/api/decks/${id}`, body);
}

export function deleteDeck(id: number): Promise<void> {
	return send('DELETE', `/api/decks/${id}`);
}

export function setDeckCard(
	id: number,
	entry: { card_id: string; board: Board; qty: number }
): Promise<DeckDetail> {
	return send('POST', `/api/decks/${id}/cards`, entry);
}

export function validateDeck(id: number): Promise<ValidationResult> {
	return getJSON(`/api/decks/${id}/validate`);
}

export function analyzeDeck(id: number): Promise<AnalysisResult> {
	return getJSON(`/api/decks/${id}/analysis`);
}

export function importDeck(body: {
	format: 'text' | 'arena';
	text: string;
	name?: string;
	deck_format?: string;
}): Promise<ImportResult> {
	return send('POST', '/api/decks/import', body);
}

export function exportDeck(id: number, format: 'text' | 'arena' | 'json'): Promise<string> {
	return fetch(`/api/decks/${id}/export?format=${format}`).then((r) => r.text());
}
