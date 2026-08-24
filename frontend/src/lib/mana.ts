// Parse a mana cost like "{1}{W}{U}" into individual symbol tokens ("1","W","U")
// and map color letters to display colors for the little mana pips.

export function parseMana(cost?: string | null): string[] {
	if (!cost) return [];
	const out: string[] = [];
	const re = /\{([^}]+)\}/g;
	let m: RegExpExecArray | null;
	while ((m = re.exec(cost)) !== null) out.push(m[1]);
	return out;
}

const COLOR_BG: Record<string, string> = {
	W: '#f8f4e3',
	U: '#aae0fa',
	B: '#cbc2bf',
	R: '#f9aa8f',
	G: '#9bd3ab',
	C: '#cccccc'
};

export function pipStyle(sym: string): string {
	// Generic/numeric costs and tap etc. render gray; single colors get their hue.
	const bg = COLOR_BG[sym.toUpperCase()] ?? '#d9d2c5';
	const fg = '#111';
	return `background:${bg};color:${fg};`;
}

export function pipLabel(sym: string): string {
	// Compact label for hybrid/phyrexian so pips stay small.
	if (sym.includes('/')) return sym.replace('/', '');
	if (sym === 'T') return '↻';
	return sym;
}
