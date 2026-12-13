// Utilidades de interfaz compartidas por todas las vistas.

import { ErrorApi } from "./api.js";

// ---------- HTML seguro (evita XSS) ----------

const MARCA_SEGURO = Symbol("html-seguro");

export function escapar(valor) {
  return String(valor ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function convertir(valor) {
  if (valor?.[MARCA_SEGURO]) return valor.texto;
  if (Array.isArray(valor)) return valor.map(convertir).join("");
  return escapar(valor);
}

// Template tag: html`<p>${nombre}</p>` escapa automáticamente cada valor.
// Así un emprendedor que se llame "<script>..." no puede inyectar código.
export function html(partes, ...valores) {
  const texto = partes.reduce((acumulado, parte, i) => acumulado + parte + (i < valores.length ? convertir(valores[i]) : ""), "");
  return { [MARCA_SEGURO]: true, texto };
}

export function renderizar(contenedor, fragmento) {
  contenedor.innerHTML = fragmento.texto;
}

// ---------- Avisos ----------

export function avisar(mensaje, tipo = "error") {
  const aviso = document.getElementById("aviso");
  aviso.textContent = mensaje;
  aviso.className = `aviso aviso--${tipo} aviso--visible`;
  clearTimeout(avisar.temporizador);
  avisar.temporizador = setTimeout(() => aviso.classList.remove("aviso--visible"), 4500);
}

// Ejecuta una acción y, si la API devuelve un error, lo muestra en un aviso.
export async function intentar(accion, mensajeExito) {
  try {
    const resultado = await accion();
    if (mensajeExito) avisar(mensajeExito, "ok");
    return resultado;
  } catch (error) {
    avisar(error instanceof ErrorApi ? error.message : "No pudimos conectar con el servidor. Revisá tu conexión e intentá de nuevo.");
    return undefined;
  }
}

// ---------- Confirmación ----------

// Reemplaza al confirm() del navegador por un <dialog> con el estilo del sistema.
// Devuelve una promesa: true si la persona confirma, false si cancela.
export function confirmar(mensaje, textoConfirmar = "Confirmar") {
  const dialogo = document.getElementById("confirmacion");
  dialogo.querySelector("[data-mensaje]").textContent = mensaje;
  dialogo.querySelector("[value=si]").textContent = textoConfirmar;
  dialogo.returnValue = "";
  dialogo.showModal();
  return new Promise((resolver) => {
    dialogo.addEventListener("close", () => resolver(dialogo.returnValue === "si"), { once: true });
  });
}

// ---------- Formularios ----------

export function datosDelFormulario(formulario) {
  return Object.fromEntries(new FormData(formulario));
}

// ---------- Estados ----------

const TEXTO_ESTADO = {
  pendiente: "Pendiente",
  aprobada: "Aprobada",
  rechazada: "Rechazada",
  en_espera: "En lista de espera",
  baja: "Dada de baja",
  presentado: "Presentado",
  validado: "Validado",
  observado: "Observado",
  abierta: "Inscripción abierta",
  cerrada: "Inscripción cerrada",
  cancelada: "Cancelada",
  sin_presentar: "Sin presentar",
};

export function etiquetaEstado(estado) {
  return html`<span class="etiqueta etiqueta--${estado}">${TEXTO_ESTADO[estado] ?? estado}</span>`;
}

export function formatearFecha(fechaIso) {
  return new Date(`${fechaIso.slice(0, 10)}T12:00:00`).toLocaleDateString("es-AR", {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function formatearPrecio(precio) {
  return Number(precio).toLocaleString("es-AR", { style: "currency", currency: "ARS" });
}

// ---------- Acciones por atributo data-accion ----------

// Conecta clicks y envíos de formularios con funciones, según el atributo data-accion.
// Evita poner un addEventListener por cada botón (delegación de eventos).
export function conectarAcciones(contenedor, acciones, alTerminar) {
  const ejecutar = async (evento, elemento) => {
    const accion = acciones[elemento.dataset.accion];
    if (!accion) return;
    evento.preventDefault();
    elemento.toggleAttribute("disabled", true);
    try {
      const huboCambios = await accion(elemento.dataset, elemento);
      if (huboCambios !== false) await alTerminar();
    } finally {
      elemento.toggleAttribute("disabled", false);
    }
  };
  contenedor.addEventListener("click", (evento) => {
    const boton = evento.target.closest("button[data-accion]");
    if (boton) ejecutar(evento, boton);
  });
  contenedor.addEventListener("submit", (evento) => {
    const formulario = evento.target.closest("form[data-accion]");
    if (formulario) ejecutar(evento, formulario);
  });
}
