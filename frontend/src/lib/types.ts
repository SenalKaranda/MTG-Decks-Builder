// Shapes returned by the MtGDecks backend API.

export interface ImageUris {
	small?: string;
	normal?: string;
	large?: string;
	png?: string;
	art_crop?: string;
	border_crop?: string;
}

export interface Prices {
	usd?: string | null;
	usd_foil?: string | null;
	usd_etched?: string | null;
	eur?: string | null;
	tix?: string | null;
}

export interface CardFace {
	name?: string | null;
	mana_cost?: string | null;
	type_line?: string | null;
	oracle_text?: string | null;
	power?: string | null;
	toughness?: string | null;
	loyalty?: string | null;
	image?: string | null;
}

export interface Card {
	id: string;
	oracle_id?: string | null;
	name: string;
	set_code: string;
	set_name?: string | null;
	collector_number?: string | null;
	rarity?: string | null;
	mana_cost?: string | null;
	cmc?: number | null;
	type_line?: string | null;
	oracle_text?: string | null;
	power?: string | null;
	toughness?: string | null;
	loyalty?: string | null;
	colors: string[];
	color_identity: string[];
	keywords: string[];
	legalities: Record<string, string>;
	image_uris?: ImageUris | null;
	prices?: Prices | null;
	layout?: string | null;
	released_at?: string | null;
	faces?: CardFace[] | null;
}

export interface SearchResponse {
	total: number;
	page: number;
	page_size: number;
	cards: Card[];
}

export interface SetInfo {
	code: string;
	name?: string | null;
	released_at?: string | null;
	card_count: number;
}

export type Board = 'main' | 'side';

export interface DeckSummary {
	id: number;
	name: string;
	format: string;
	enforce_legality: boolean;
	has_sideboard: boolean;
	notes?: string | null;
	created_at?: string | null;
	updated_at?: string | null;
	main_count: number;
	side_count: number;
}

export interface DeckEntry {
	qty: number;
	board: Board;
	card: Card;
}

export interface DeckDetail extends DeckSummary {
	cards: DeckEntry[];
}

export interface ValidationIssue {
	level: 'error' | 'warning';
	message: string;
	card_name?: string | null;
}

export interface ValidationResult {
	format: string;
	ok: boolean;
	issues: ValidationIssue[];
}

export interface ImportResult {
	deck_id: number;
	resolved: number;
	unresolved: string[];
}

export interface AnalysisResult {
	main_count: number;
	land_count: number;
	nonland_count: number;
	curve: { cmc: number; count: number }[];
	colors: { color: string; count: number }[];
	types: { type: string; count: number }[];
	rarities: { rarity: string; count: number }[];
	price: { usd: number; missing: number };
	opening_hand: {
		hand_size: number;
		lands: { k: number; p_exact: number; p_at_least: number }[];
		expected_lands: number;
	};
}
