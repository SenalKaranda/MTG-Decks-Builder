// Helpers for two-faced cards.
//
// Two categories:
//   * "flippable" — each face has its OWN image (transform, modal_dfc,
//     double_faced_token, reversible, art_series). We let the user flip the art.
//   * one-image multi-face — split / adventure / flip cards: the single image
//     already shows everything, but we can still show each face's text.
import type { Card } from './types';

/** Front/back image URLs if the card is a genuine two-image card, else null. */
export function faceImages(card: Card): [string, string] | null {
	const f = card.faces;
	if (f && f.length === 2 && f[0].image && f[1].image) {
		return [f[0].image, f[1].image];
	}
	return null;
}

/** True when the art can be flipped between two distinct face images. */
export function isFlippable(card: Card): boolean {
	return faceImages(card) !== null;
}

/** True when the card has multiple text faces (any layout: DFC, split, adventure…). */
export function hasMultipleFaces(card: Card): boolean {
	return !!card.faces && card.faces.length > 1;
}
