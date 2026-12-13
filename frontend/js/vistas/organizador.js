// Vista del organizador: revisar requisitos, gestionar sus ferias y el catálogo de requisitos.

import { api } from "../api.js";
import { icono } from "../iconos.js";
import {
  avisar,
  conectarAcciones,
  confirmar,
  datosDelFormulario,
  etiquetaEstado,
  formatearFecha,
  html,
  intentar,
  renderizar,
} from "../ui.js";
import { sesion } from "../sesion.js";

const PESTANIAS = [
  { id: "revisar", titulo: "Revisar requisitos" },
  { id: "ferias", titulo: "Mis ferias" },
  { id: "requisitos", titulo: "Catálogo de requisitos" },
];
const FILTROS_REVISION = [
  { id: "por_revisar", titulo: "Con requisitos por revisar" },
  { id: "todos", titulo: "Todos" },
];
const MENSAJE_SIN_RESULTADOS = {
  por_revisar: "Ningún emprendimiento tiene requisitos esperando revisión. Tocá «Todos» para verlos a todos.",
  todos: "Todavía no hay emprendimientos registrados.",
};

const ESTADOS_POSTULACION = ["pendiente", "en_espera", "aprobada", "rechazada", "baja"];

// ---------- Pestaña: revisar requisitos presentados ----------

const tienePorRevisar = (emprendimiento) => emprendimiento.presentaciones.some((p) => p.estado === "presentado");

async function cargarRevision(filtro) {
  const [emprendimientos, requisitos] = await Promise.all([api.emprendimientos.listar(), api.requisitos.listar()]);
  const conPresentaciones = await Promise.all(
    emprendimientos.map(async (e) => ({ ...e, presentaciones: await api.emprendimientos.presentaciones(e.id) })),
  );
  const visibles = filtro === "todos" ? conPresentaciones : conPresentaciones.filter(tienePorRevisar);
  return { emprendimientos: visibles, requisitos, filtro };
}

function plantillaPresentacion(emprendimiento, presentacion, requisitos) {
  const requisito = requisitos.find((r) => r.id === presentacion.requisito_id);
  const ids = html`data-emprendimiento="${emprendimiento.id}" data-requisito="${presentacion.requisito_id}"`;
  return html`
    <li class="requisito">
      <div class="requisito__encabezado">
        <strong>${requisito?.nombre ?? presentacion.requisito_id}</strong>
        ${etiquetaEstado(presentacion.estado)}
      </div>
      ${presentacion.comentario ? html`<p class="sutil">“${presentacion.comentario}”</p>` : ""}
      ${presentacion.observacion ? html`<p class="observacion">Observación: ${presentacion.observacion}</p>` : ""}
      ${presentacion.estado === "presentado" ? html`
        <div class="acciones">
          <button class="boton boton--chico boton--primario" data-accion="validarRequisito" ${ids}>Validar</button>
          <form class="en-linea" data-accion="observarRequisito" ${ids}>
            <input name="motivo" placeholder="Qué hay que corregir" required minlength="5" aria-label="Motivo de la observación">
            <button class="boton boton--chico">Observar</button>
          </form>
        </div>` : ""}
    </li>
  `;
}

function plantillaRevision({ emprendimientos, requisitos, filtro }) {
  const validados = (e) => e.presentaciones.filter((p) => p.estado === "validado").length;
  const sinPresentar = (e) => requisitos.filter((r) => !e.presentaciones.some((p) => p.requisito_id === r.id));
  return html`
    <div class="filtros" role="group" aria-label="Filtrar emprendimientos">
      ${FILTROS_REVISION.map((f) => html`
        <button class="boton boton--chico ${f.id === filtro ? "boton--activo" : ""}" data-accion="filtrarRevision" data-filtro="${f.id}">${f.titulo}</button>`)}
    </div>
    ${emprendimientos.length ? "" : html`<p class="sutil">${MENSAJE_SIN_RESULTADOS[filtro]}</p>`}
    <div class="grilla">
      ${emprendimientos.map((e) => html`
        <article class="tarjeta">
          <header class="tarjeta__encabezado">
            <div><h3>${e.nombre}</h3><p class="meta">${e.rubro}<span>${icono("ubicacion")} ${e.localidad}</span></p></div>
            <span class="etiqueta etiqueta--${validados(e) === requisitos.length ? "completo" : "incompleto"}">
              Requisitos ${validados(e)}/${requisitos.length}
            </span>
          </header>
          <ul class="lista">${e.presentaciones.map((p) => plantillaPresentacion(e, p, requisitos))}</ul>
          ${sinPresentar(e).length ? html`<p class="sutil">Sin presentar: ${sinPresentar(e).map((r) => r.nombre).join(", ")}</p>` : ""}
        </article>`)}
    </div>
  `;
}

// ---------- Pestaña: mis ferias ----------

async function cargarFerias(estadoPostulacion) {
  const yo = sesion.usuario();
  const [ferias, emprendimientos] = await Promise.all([api.ferias.listar(), api.emprendimientos.listar()]);
  const mias = ferias.filter((f) => f.organizador_id === yo.id);
  const conPostulaciones = await Promise.all(
    mias.map(async (f) => ({ ...f, postulaciones: await api.ferias.postulaciones(f.id, estadoPostulacion) })),
  );
  return { ferias: conPostulaciones, emprendimientos, estadoPostulacion };
}

function camposFeria(f = {}) {
  return html`
    <label>Nombre <input name="nombre" required minlength="3" value="${f.nombre ?? ""}"></label>
    <label>Lugar <input name="lugar" required minlength="3" placeholder="Costanera de Posadas" value="${f.lugar ?? ""}"></label>
    <label>Fecha <input name="fecha" type="date" required value="${f.fecha ?? ""}"></label>
    <label>Cupo de puestos <input name="cupo_puestos" type="number" min="1" required value="${f.cupo_puestos ?? ""}"></label>
  `;
}

function botonesPostulacion(postulacion, feria) {
  if (feria.estado === "cancelada") return [];
  const boton = (accion, texto, estilo = "") =>
    html`<button class="boton boton--chico ${estilo}" data-accion="${accion}" data-postulacion="${postulacion.id}">${texto}</button>`;
  const porEstado = {
    pendiente: [boton("aprobarPostulacion", "Aprobar", "boton--primario"), boton("rechazarPostulacion", "Rechazar", "boton--peligro")],
    en_espera: [boton("aprobarPostulacion", "Aprobar si hay lugar", "boton--primario"), boton("bajaPostulacion", "Dar de baja", "boton--peligro")],
    aprobada: [boton("bajaPostulacion", "Dar de baja", "boton--peligro")],
  };
  return porEstado[postulacion.estado] ?? [];
}

function plantillaFeria(feria, emprendimientos, estadoPostulacion) {
  const nombre = (id) => emprendimientos.find((e) => e.id === id)?.nombre ?? `Emprendimiento ${id}`;
  const editable = feria.estado !== "cancelada";
  return html`
    <article class="tarjeta">
      <header class="tarjeta__encabezado">
        <h3>${feria.nombre}</h3>
        ${etiquetaEstado(feria.estado)}
      </header>
      <p class="meta"><span>${icono("ubicacion")} ${feria.lugar}</span><span>${icono("calendario")} ${formatearFecha(feria.fecha)}</span></p>
      <p class="cupo">${icono("puestos")} Puestos ocupados: <strong>${feria.puestos_ocupados} / ${feria.cupo_puestos}</strong></p>

      <h4>Postulaciones, por orden de llegada</h4>
      ${feria.postulaciones.length ? "" : html`<p class="sutil">No hay postulaciones${estadoPostulacion ? " en este estado" : ""}.</p>`}
      <ul class="lista">
        ${feria.postulaciones.map((p) => html`
          <li class="fila">
            <span>${nombre(p.emprendimiento_id)}</span>
            ${etiquetaEstado(p.estado)}
            <span class="acciones">${botonesPostulacion(p, feria)}</span>
          </li>`)}
      </ul>

      ${editable ? html`
        <details class="editar">
          <summary>Editar feria</summary>
          <form class="formulario" data-accion="editarFeria" data-feria="${feria.id}">
            ${camposFeria(feria)}
            <button class="boton boton--primario">Guardar cambios</button>
          </form>
        </details>
        <div class="acciones">
          ${feria.estado === "abierta" ? html`<button class="boton boton--chico" data-accion="cerrarFeria" data-feria="${feria.id}">Cerrar inscripción</button>` : ""}
          <button class="boton boton--chico boton--peligro" data-accion="cancelarFeria" data-feria="${feria.id}">Cancelar feria</button>
        </div>` : ""}
    </article>
  `;
}

function plantillaFerias({ ferias, emprendimientos, estadoPostulacion }) {
  const filtros = [{ id: "", titulo: "Todas" }, ...ESTADOS_POSTULACION.map((e) => ({ id: e, titulo: null }))];
  return html`
    <details class="tarjeta" ${ferias.length ? "" : html`open`}>
      <summary>${icono("agregar")} Crear una feria</summary>
      <form data-accion="crearFeria" class="formulario">
        ${camposFeria()}
        <button class="boton boton--primario">Crear feria</button>
      </form>
    </details>
    <div class="filtros" role="group" aria-label="Filtrar postulaciones por estado">
      <span class="sutil">Ver postulaciones:</span>
      ${filtros.map((f) => html`
        <button class="boton boton--chico ${f.id === (estadoPostulacion ?? "") ? "boton--activo" : ""}" data-accion="filtrarPostulaciones" data-estado="${f.id}">
          ${f.titulo ?? etiquetaEstado(f.id)}
        </button>`)}
    </div>
    <div class="grilla">${ferias.map((f) => plantillaFeria(f, emprendimientos, estadoPostulacion))}</div>
  `;
}

// ---------- Pestaña: catálogo de requisitos ----------

function camposRequisito(r = {}) {
  return html`
    <label>Nombre <input name="nombre" required minlength="3" placeholder="Carnet de manipulación de alimentos" value="${r.nombre ?? ""}"></label>
    <label>Descripción <input name="descripcion" value="${r.descripcion ?? ""}"></label>
  `;
}

function plantillaRequisitos(requisitos) {
  return html`
    <div class="grilla">
      <article class="tarjeta">
        <h3>Requisitos para participar</h3>
        <p class="sutil">Para aprobar una postulación, el emprendimiento tiene que tener todos validados.</p>
        ${requisitos.length ? "" : html`<p class="sutil">Todavía no hay requisitos cargados.</p>`}
        <ul class="lista">
          ${requisitos.map((r) => html`
            <li class="requisito">
              <strong>${r.nombre}</strong>${r.descripcion ? html` <span class="sutil">— ${r.descripcion}</span>` : ""}
              <details class="editar">
                <summary>Editar</summary>
                <form class="formulario" data-accion="editarRequisito" data-requisito="${r.id}">
                  ${camposRequisito(r)}
                  <div class="acciones">
                    <button class="boton boton--chico boton--primario">Guardar</button>
                    <button type="button" class="boton boton--chico boton--peligro" data-accion="eliminarRequisito" data-requisito="${r.id}">Borrar</button>
                  </div>
                </form>
              </details>
            </li>`)}
        </ul>
      </article>
      <form class="tarjeta formulario" data-accion="crearRequisito">
        <h3>Nuevo requisito</h3>
        ${camposRequisito()}
        <button class="boton boton--primario">Agregar requisito</button>
      </form>
    </div>
  `;
}

// ---------- Montaje ----------

const CARGAR_PESTANIA = {
  revisar: async (estado) => plantillaRevision(await cargarRevision(estado.filtroRevision)),
  ferias: async (estado) => plantillaFerias(await cargarFerias(estado.estadoPostulacion)),
  requisitos: async () => plantillaRequisitos(await api.requisitos.listar()),
};

function plantillaPestanias(activa) {
  return html`
    <nav class="pestanias" aria-label="Secciones">
      ${PESTANIAS.map((p) => html`
        <a href="#/organizador/${p.id}" class="pestania ${p.id === activa ? "pestania--activa" : ""}"
           ${p.id === activa ? html`aria-current="page"` : ""}>${p.titulo}</a>`)}
    </nav>
  `;
}

const datosFeria = (formulario) => {
  const datos = datosDelFormulario(formulario);
  return { ...datos, cupo_puestos: Number(datos.cupo_puestos) };
};

const datosRequisito = (formulario) => {
  const datos = datosDelFormulario(formulario);
  return { ...datos, descripcion: datos.descripcion || null };
};

export function montarOrganizador(contenedor, pestania = "revisar") {
  const activa = CARGAR_PESTANIA[pestania] ? pestania : "revisar";
  const estado = { filtroRevision: "por_revisar", estadoPostulacion: null };

  const refrescar = async () => {
    const contenido = await intentar(() => CARGAR_PESTANIA[activa](estado));
    if (contenido) renderizar(contenedor, html`${plantillaPestanias(activa)}${contenido}`);
  };

  conectarAcciones(
    contenedor,
    {
      // Revisión de requisitos
      filtrarRevision: async ({ filtro }) => {
        estado.filtroRevision = filtro;
      },
      validarRequisito: ({ emprendimiento, requisito }) =>
        intentar(() => api.emprendimientos.validarRequisito(emprendimiento, requisito), "Requisito validado"),
      observarRequisito: ({ emprendimiento, requisito }, formulario) =>
        intentar(() => api.emprendimientos.observarRequisito(emprendimiento, requisito, datosDelFormulario(formulario).motivo), "Requisito observado"),

      // Ferias
      filtrarPostulaciones: async ({ estado: elegido }) => {
        estado.estadoPostulacion = elegido || null;
      },
      crearFeria: (_, formulario) => intentar(() => api.ferias.crear(datosFeria(formulario)), "Feria creada"),
      editarFeria: ({ feria }, formulario) =>
        intentar(() => api.ferias.editar(feria, datosFeria(formulario)), "Feria actualizada"),
      cerrarFeria: async ({ feria }) =>
        (await confirmar("¿Cerrar la inscripción? Ya no se van a poder postular.", "Cerrar inscripción")) &&
        intentar(() => api.ferias.cerrar(feria), "Inscripción cerrada"),
      cancelarFeria: async ({ feria }) =>
        (await confirmar("¿Cancelar la feria? No se puede deshacer.", "Cancelar feria")) &&
        intentar(() => api.ferias.cancelar(feria), "Feria cancelada"),

      // Postulaciones
      aprobarPostulacion: async ({ postulacion }) => {
        const resultado = await intentar(() => api.postulaciones.aprobar(postulacion));
        if (!resultado) return;
        const aprobada = resultado.estado === "aprobada";
        avisar(aprobada ? "Postulación aprobada" : "Sin cupo: quedó en lista de espera", aprobada ? "ok" : "info");
      },
      rechazarPostulacion: ({ postulacion }) =>
        intentar(() => api.postulaciones.rechazar(postulacion), "Postulación rechazada"),
      bajaPostulacion: async ({ postulacion }) => {
        if (!(await confirmar("¿Dar de baja esta postulación?", "Dar de baja"))) return false;
        const resultado = await intentar(() => api.postulaciones.darDeBaja(postulacion));
        if (resultado) {
          avisar(resultado.promovida_desde_lista_de_espera ? "Baja registrada: subió el primero de la lista de espera" : "Baja registrada", "ok");
        }
      },

      // Catálogo de requisitos
      crearRequisito: (_, formulario) => intentar(() => api.requisitos.crear(datosRequisito(formulario)), "Requisito creado"),
      editarRequisito: ({ requisito }, formulario) =>
        intentar(() => api.requisitos.editar(requisito, datosRequisito(formulario)), "Requisito actualizado"),
      eliminarRequisito: async ({ requisito }) =>
        (await confirmar("¿Borrar este requisito del catálogo?", "Borrar")) && intentar(() => api.requisitos.eliminar(requisito), "Requisito borrado"),
    },
    refrescar,
  );
  return refrescar();
}
