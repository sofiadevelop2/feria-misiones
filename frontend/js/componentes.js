// Piezas visuales que comparten las vistas del emprendedor y del organizador.
// Cada función recibe datos y devuelve HTML seguro (ver html`` en ui.js).

import { icono } from "./iconos.js";
import { etiquetaEstado, formatearFecha, html } from "./ui.js";

const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

// Encabezado de cada pantalla: título y una línea que explica qué se hace ahí.
export function encabezadoVista(titulo, bajada) {
  return html`
    <header class="encabezado-vista">
      <h1>${titulo}</h1>
      <p>${bajada}</p>
    </header>
  `;
}

// Fila de recuadros con un número grande y su rótulo.
export function resumen(datos) {
  return html`
    <div class="resumen">
      ${datos.map((dato) => html`
        <div class="dato dato--${dato.tono ?? "neutro"}">
          <span class="dato__rotulo">${dato.rotulo}</span>
          <span class="dato__valor">${dato.valor}</span>
        </div>`)}
    </div>
  `;
}

// La fecha como un bloque: el día grande y el mes abajo.
function fechaBloque(fechaIso) {
  const [, mes, dia] = fechaIso.slice(0, 10).split("-").map(Number);
  return html`
    <div class="fecha-bloque" aria-hidden="true">
      <span class="fecha-bloque__dia">${dia}</span>
      <span class="fecha-bloque__mes">${MESES[mes - 1]}</span>
    </div>
  `;
}

// Cabecera de una feria: fecha en bloque, nombre, lugar y estado.
export function cabeceraFeria(feria) {
  return html`
    <header class="feria__cabecera">
      ${fechaBloque(feria.fecha)}
      <div class="feria__datos">
        <div class="feria__titulo"><h3>${feria.nombre}</h3>${etiquetaEstado(feria.estado)}</div>
        <p class="meta"><span>${icono("ubicacion")} ${feria.lugar}</span><span>${icono("calendario")} ${formatearFecha(feria.fecha)}</span></p>
      </div>
    </header>
  `;
}

// Barra que muestra cuántos puestos de la feria ya están ocupados.
export function barraCupo(ocupados, total) {
  const porcentaje = total ? Math.min(100, Math.round((ocupados / total) * 100)) : 0;
  const lleno = ocupados >= total;
  return html`
    <div class="cupo">
      <div class="cupo__texto">
        <span>${icono("puestos")} Puestos ocupados</span>
        <strong>${ocupados} de ${total}</strong>
      </div>
      <div class="cupo__barra ${lleno ? "cupo__barra--llena" : ""}" role="progressbar"
           aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${ocupados}" aria-label="Puestos ocupados">
        <span style="width: ${porcentaje}%"></span>
      </div>
    </div>
  `;
}

// Un cuadradito por requisito del catálogo, coloreado según su estado.
export function cuadrosRequisitos(requisitos, presentaciones) {
  const estadoDe = (requisito) =>
    presentaciones.find((p) => p.requisito_id === requisito.id)?.estado ?? "sin_presentar";
  const validados = presentaciones.filter((p) => p.estado === "validado").length;
  return html`
    <div class="progreso">
      <div class="progreso__cuadros" aria-hidden="true">
        ${requisitos.map((r) => html`<span class="cuadro cuadro--${estadoDe(r)}" title="${r.nombre}"></span>`)}
      </div>
      <span class="progreso__texto">${validados} de ${requisitos.length} requisitos validados</span>
    </div>
  `;
}
