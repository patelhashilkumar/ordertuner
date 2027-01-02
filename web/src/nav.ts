/** The links hang from the top like strips of sachets. The one of the section on screen hangs lower. */
export function startNav() {
	const links = [...document.querySelectorAll<HTMLAnchorElement>(".top nav a[href^='#']")];
	const sections = links.map((link) => document.querySelector<HTMLElement>(link.hash));
	const update = () => {
		const line = innerHeight * 0.4;
		const at = sections.findLastIndex(
			(section) => section && section.getBoundingClientRect().top < line,
		);
		for (const [i, link] of links.entries())
			if (i === at) link.setAttribute("aria-current", "true");
			else link.removeAttribute("aria-current");
	};
	addEventListener("scroll", update, { passive: true });
	update();
}
