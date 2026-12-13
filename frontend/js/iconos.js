// Íconos SVG en línea (trazo de 24x24). Reemplazan a los emojis:
// se ven igual en todos los sistemas operativos y toman el color del texto.

import { html } from "./ui.js";

const svg = (trazos) => html`<svg class="icono" viewBox="0 0 24 24" aria-hidden="true" focusable="false">${trazos}</svg>`;

const ICONOS = {
  ubicacion: () => svg(html`<path d="M12 21s-7-6.2-7-11a7 7 0 0 1 14 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>`),
  calendario: () => svg(html`<rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/>`),
  agregar: () => svg(html`<path d="M12 5v14M5 12h14"/>`),
  puestos: () => svg(html`<path d="M3 21h18M5 21V10l7-6 7 6v11"/><path d="M10 21v-6h4v6"/>`),
};

export function icono(nombre) {
  return ICONOS[nombre]();
}
