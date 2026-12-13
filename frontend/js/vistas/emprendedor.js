// Vista del emprendedor: sus emprendimientos, productos, requisitos y postulaciones.

import { api } from "../api.js";
import { barraCupo, cabeceraFeria, cuadrosRequisitos, encabezadoVista, resumen } from "../componentes.js";
import { icono } from "../iconos.js";
import { sesion } from "../sesion.js";
import {
  conectarAcciones,
  confirmar,
  datosDelFormulario,
  etiquetaEstado,
  formatearFecha,
  formatearPrecio,
  html,
  intentar,
  renderizar,
} from "../ui.js";

const POSTULACION_ACTIVA = new Set(["pendiente", "aprobada", "en_espera"]);

// ---------- Datos ----------

async function cargarDatos() {
  const [emprendimientos, requisitos, ferias] = await Promise.all([
    api.emprendimientos.mios(),
    api.requisitos.listar(),
    api.ferias.listar(),
  ]);
  const detalles = await Promise.all(emprendimientos.map(cargarDetalle));
  return { emprendimientos: detalles, requisitos, ferias };
}

async function cargarDetalle(emprendimiento) {
  const [presentaciones, productos, postulaciones] = await Promise.all([
    api.emprendimientos.presentaciones(emprendimiento.id),
    api.emprendimientos.productos(emprendimiento.id),
    api.emprendimientos.postulaciones(emprendimiento.id),
  ]);
  return { ...emprendimiento, presentaciones, productos, postulaciones };
}

function cantidadValidados(emprendimiento) {
  return emprendimiento.presentaciones.filter((p) => p.estado === "validado").length;
}

// El SRS permite postularse una sola vez por feria (aunque después se haya dado de baja).
function yaSePostulo(emprendimiento, feria) {
  return emprendimiento.postulaciones.some((p) => p.feria_id === feria.id);
}

// ---------- Plantillas: formularios reutilizados para crear y editar ----------

function camposEmprendimiento(e = {}) {
  return html`
    <label>Nombre del emprendimiento <input name="nombre" required minlength="3" value="${e.nombre ?? ""}"></label>
    <label>Rubro <input name="rubro" required minlength="3" placeholder="Yerba mate, artesanías, dulces…" value="${e.rubro ?? ""}"></label>
    <label>Localidad <input name="localidad" required minlength="3" placeholder="Oberá" value="${e.localidad ?? ""}"></label>
    <label>Descripción <small>Opcional</small><textarea name="descripcion" rows="2">${e.descripcion ?? ""}</textarea></label>
  `;
}

function camposProducto(p = {}) {
  return html`
    <input name="nombre" placeholder="Producto" required minlength="2" aria-label="Nombre del producto" value="${p.nombre ?? ""}">
    <input name="precio" type="number" min="0" step="0.01" placeholder="Precio" required aria-label="Precio" value="${p.precio ?? ""}">
    <input name="descripcion" placeholder="Descripción (opcional)" aria-label="Descripción del producto" value="${p.descripcion ?? ""}">
  `;
}

// ---------- Plantillas ----------

function plantillaRequisito(emprendimiento, requisito) {
  const presentacion = emprendimiento.presentaciones.find((p) => p.requisito_id === requisito.id);
  const estado = presentacion?.estado ?? "sin_presentar";
  const puedePresentar = !presentacion || estado === "observado";
  const accion = presentacion ? "volverAPresentar" : "presentar";
  return html`
    <li class="requisito">
      <div class="requisito__encabezado">
        <strong>${requisito.nombre}</strong>
        ${etiquetaEstado(estado)}
      </div>
      ${presentacion?.observacion ? html`<p class="observacion">Observación: ${presentacion.observacion}</p>` : ""}
      ${puedePresentar ? html`
        <form class="en-linea" data-accion="${accion}" data-emprendimiento="${emprendimiento.id}" data-requisito="${requisito.id}">
          <input name="comentario" placeholder="Comentario (opcional)" aria-label="Comentario">
          <button class="boton boton--chico">${presentacion ? "Presentar nuevamente" : "Presentar"}</button>
        </form>` : ""}
    </li>
  `;
}

function plantillaProducto(emprendimiento, producto) {
  const ids = html`data-emprendimiento="${emprendimiento.id}" data-producto="${producto.id}"`;
  return html`
    <li class="fila">
      <span><strong>${producto.nombre}</strong>${producto.descripcion ? html` <span class="sutil">· ${producto.descripcion}</span>` : ""}</span>
      <span class="precio">${formatearPrecio(producto.precio)}</span>
      <details class="editar">
        <summary>Editar</summary>
        <form class="en-linea" data-accion="editarProducto" ${ids}>
          ${camposProducto(producto)}
          <button class="boton boton--chico boton--primario">Guardar</button>
          <button type="button" class="boton boton--chico boton--peligro" data-accion="quitarProducto" ${ids}>Eliminar</button>
        </form>
      </details>
    </li>
  `;
}

function plantillaPostulacion(postulacion, ferias) {
  const feria = ferias.find((f) => f.id === postulacion.feria_id);
  return html`
    <li class="fila postulacion postulacion--${postulacion.estado}">
      <span>
        <strong>${feria?.nombre ?? `Feria ${postulacion.feria_id}`}</strong>
        ${feria ? html`<span class="sutil"> · ${formatearFecha(feria.fecha)}</span>` : ""}
      </span>
      <span class="acciones">
        ${etiquetaEstado(postulacion.estado)}
        ${POSTULACION_ACTIVA.has(postulacion.estado) ? html`
          <button class="boton boton--chico boton--peligro" data-accion="darDeBaja" data-postulacion="${postulacion.id}">Dar de baja</button>` : ""}
      </span>
    </li>
  `;
}

function plantillaEmprendimiento(emprendimiento, requisitos, ferias) {
  const completo = cantidadValidados(emprendimiento) === requisitos.length;
  return html`
    <article class="tarjeta">
      <header class="tarjeta__encabezado">
        <div>
          <h3>${emprendimiento.nombre}</h3>
          <p class="meta"><span>${emprendimiento.rubro}</span><span>${icono("ubicacion")} ${emprendimiento.localidad}</span></p>
        </div>
      </header>
      ${emprendimiento.descripcion ? html`<p>${emprendimiento.descripcion}</p>` : ""}
      <details class="editar">
        <summary>Editar datos</summary>
        <form class="formulario" data-accion="editarEmprendimiento" data-emprendimiento="${emprendimiento.id}">
          ${camposEmprendimiento(emprendimiento)}
          <button class="boton boton--primario">Guardar cambios</button>
        </form>
      </details>

      <h4>Requisitos</h4>
      ${cuadrosRequisitos(requisitos, emprendimiento.presentaciones)}
      ${completo ? "" : html`<p class="sutil">Para que se aprueben tus postulaciones, la organización debe validar todos los requisitos.</p>`}
      <ul class="lista">${requisitos.map((r) => plantillaRequisito(emprendimiento, r))}</ul>

      <h4>Productos</h4>
      ${emprendimiento.productos.length ? "" : html`<p class="sutil">Todavía no cargaste productos.</p>`}
      <ul class="lista">${emprendimiento.productos.map((p) => plantillaProducto(emprendimiento, p))}</ul>
      <form class="en-linea" data-accion="agregarProducto" data-emprendimiento="${emprendimiento.id}">
        ${camposProducto()}
        <button class="boton boton--chico">${icono("agregar")} Agregar producto</button>
      </form>

      ${emprendimiento.postulaciones.length ? html`
        <h4>Postulaciones</h4>
        <ul class="lista">${emprendimiento.postulaciones.map((p) => plantillaPostulacion(p, ferias))}</ul>` : ""}
    </article>
  `;
}

function plantillaFeria(feria, emprendimientos) {
  const disponibles = emprendimientos.filter((e) => !yaSePostulo(e, feria));
  const sinEmprendimientos = emprendimientos.length === 0;
  return html`
    <article class="tarjeta feria">
      ${cabeceraFeria(feria)}
      ${barraCupo(feria.puestos_ocupados, feria.cupo_puestos)}
      ${disponibles.length ? html`
        <form class="en-linea" data-accion="postular" data-feria="${feria.id}">
          <select name="emprendimiento" aria-label="Emprendimiento a postular">
            ${disponibles.map((e) => html`<option value="${e.id}">${e.nombre}</option>`)}
          </select>
          <button class="boton boton--chico boton--primario">Postular</button>
        </form>` : html`<p class="sutil">${sinEmprendimientos ? "Registrá un emprendimiento para postularte." : "Ya enviaste tu postulación a esta feria."}</p>`}
    </article>
  `;
}

function plantilla({ emprendimientos, requisitos, ferias }) {
  const abiertas = ferias.filter((f) => f.estado === "abierta");
  const postulaciones = emprendimientos.flatMap((e) => e.postulaciones);
  const activas = postulaciones.filter((p) => POSTULACION_ACTIVA.has(p.estado)).length;
  const aprobadas = postulaciones.filter((p) => p.estado === "aprobada").length;
  return html`
    ${encabezadoVista(`Hola, ${sesion.usuario().nombre}`, "Gestioná tus emprendimientos, la documentación y tus postulaciones a ferias.")}
    ${resumen([
      { rotulo: "Emprendimientos", valor: emprendimientos.length },
      { rotulo: "Postulaciones activas", valor: activas, tono: "celeste" },
      { rotulo: "Postulaciones aprobadas", valor: aprobadas, tono: "salvia" },
      { rotulo: "Ferias abiertas", valor: abiertas.length, tono: "arena" },
    ])}

    <section>
      <h2>Mis emprendimientos</h2>
      ${emprendimientos.length ? "" : html`<p class="sutil">Todavía no registraste emprendimientos. Empezá con el formulario de abajo.</p>`}
      <div class="grilla">${emprendimientos.map((e) => plantillaEmprendimiento(e, requisitos, ferias))}</div>

      <details class="tarjeta" ${emprendimientos.length ? "" : html`open`}>
        <summary>${icono("agregar")} Registrar emprendimiento</summary>
        <form data-accion="crearEmprendimiento" class="formulario">
          ${camposEmprendimiento()}
          <button class="boton boton--primario">Registrar emprendimiento</button>
        </form>
      </details>
    </section>

    <section>
      <h2>Ferias con inscripción abierta</h2>
      ${abiertas.length ? "" : html`<p class="sutil">Por el momento no hay ferias con inscripción abierta.</p>`}
      <div class="grilla">${abiertas.map((f) => plantillaFeria(f, emprendimientos))}</div>
    </section>
  `;
}

// ---------- Montaje ----------

// El formulario manda textos; la descripción vacía se guarda como "sin descripción".
function datosConDescripcion(formulario) {
  const datos = datosDelFormulario(formulario);
  return { ...datos, descripcion: datos.descripcion || null };
}

export function montarEmprendedor(contenedor) {
  const refrescar = async () => {
    const datos = await intentar(cargarDatos);
    if (datos) renderizar(contenedor, plantilla(datos));
  };

  conectarAcciones(
    contenedor,
    {
      crearEmprendimiento: (_, formulario) =>
        intentar(() => api.emprendimientos.crear(datosConDescripcion(formulario)), "Emprendimiento registrado"),
      editarEmprendimiento: ({ emprendimiento }, formulario) =>
        intentar(() => api.emprendimientos.editar(emprendimiento, datosConDescripcion(formulario)), "Cambios guardados"),
      agregarProducto: ({ emprendimiento }, formulario) =>
        intentar(() => api.emprendimientos.agregarProducto(emprendimiento, datosConDescripcion(formulario)), "Producto agregado"),
      editarProducto: ({ emprendimiento, producto }, formulario) =>
        intentar(() => api.emprendimientos.editarProducto(emprendimiento, producto, datosConDescripcion(formulario)), "Producto actualizado"),
      quitarProducto: async ({ emprendimiento, producto }) =>
        (await confirmar("¿Eliminar este producto?", "Eliminar")) &&
        intentar(() => api.emprendimientos.quitarProducto(emprendimiento, producto), "Producto eliminado"),
      presentar: ({ emprendimiento, requisito }, formulario) =>
        intentar(() => api.emprendimientos.presentarRequisito(emprendimiento, Number(requisito), datosDelFormulario(formulario).comentario || null), "Requisito presentado"),
      volverAPresentar: ({ emprendimiento, requisito }, formulario) =>
        intentar(() => api.emprendimientos.volverAPresentar(emprendimiento, Number(requisito), datosDelFormulario(formulario).comentario || null), "Requisito presentado nuevamente"),
      postular: ({ feria }, formulario) =>
        intentar(() => api.ferias.postular(feria, Number(datosDelFormulario(formulario).emprendimiento)), "Postulación enviada. Queda pendiente de aprobación."),
      darDeBaja: async ({ postulacion }) =>
        (await confirmar("¿Dar de baja tu postulación? No vas a poder volver a postularte a esta feria.", "Dar de baja")) &&
        intentar(() => api.postulaciones.darDeBaja(postulacion), "Postulación dada de baja"),
    },
    refrescar,
  );
  return refrescar();
}
