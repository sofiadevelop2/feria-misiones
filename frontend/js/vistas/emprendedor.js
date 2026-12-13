// Vista del emprendedor: sus emprendimientos, productos, requisitos y postulaciones.

import { api } from "../api.js";
import { icono } from "../iconos.js";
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
    <label>Nombre <input name="nombre" required minlength="3" value="${e.nombre ?? ""}"></label>
    <label>Rubro <input name="rubro" required minlength="3" placeholder="Yerba mate, artesanías, dulces…" value="${e.rubro ?? ""}"></label>
    <label>Localidad <input name="localidad" required minlength="3" placeholder="Oberá" value="${e.localidad ?? ""}"></label>
    <label>Descripción <textarea name="descripcion" rows="2">${e.descripcion ?? ""}</textarea></label>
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
          <button class="boton boton--chico">${presentacion ? "Volver a presentar" : "Presentar"}</button>
        </form>` : ""}
    </li>
  `;
}

function plantillaProducto(emprendimiento, producto) {
  const ids = html`data-emprendimiento="${emprendimiento.id}" data-producto="${producto.id}"`;
  return html`
    <li class="fila">
      <span><strong>${producto.nombre}</strong>${producto.descripcion ? html` <span class="sutil">· ${producto.descripcion}</span>` : ""}</span>
      <span>${formatearPrecio(producto.precio)}</span>
      <details class="editar">
        <summary>Editar</summary>
        <form class="en-linea" data-accion="editarProducto" ${ids}>
          ${camposProducto(producto)}
          <button class="boton boton--chico boton--primario">Guardar</button>
          <button type="button" class="boton boton--chico boton--peligro" data-accion="quitarProducto" ${ids}>Quitar</button>
        </form>
      </details>
    </li>
  `;
}

function plantillaPostulacion(postulacion, ferias) {
  const feria = ferias.find((f) => f.id === postulacion.feria_id);
  return html`
    <li class="fila">
      <span>${feria?.nombre ?? `Feria ${postulacion.feria_id}`} · ${feria ? formatearFecha(feria.fecha) : ""}</span>
      ${etiquetaEstado(postulacion.estado)}
      ${POSTULACION_ACTIVA.has(postulacion.estado) ? html`
        <button class="boton boton--chico boton--peligro" data-accion="darDeBaja" data-postulacion="${postulacion.id}">Darme de baja</button>` : ""}
    </li>
  `;
}

function plantillaEmprendimiento(emprendimiento, requisitos, ferias) {
  const validados = cantidadValidados(emprendimiento);
  const completo = validados === requisitos.length;
  return html`
    <article class="tarjeta">
      <header class="tarjeta__encabezado">
        <div>
          <h3>${emprendimiento.nombre}</h3>
          <p class="meta">${emprendimiento.rubro}<span>${icono("ubicacion")} ${emprendimiento.localidad}</span></p>
        </div>
        <span class="etiqueta etiqueta--${completo ? "completo" : "incompleto"}">Requisitos ${validados}/${requisitos.length}</span>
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
      ${completo ? "" : html`<p class="sutil">Para que aprueben tus postulaciones, el organizador tiene que validar todos.</p>`}
      <ul class="lista">${requisitos.map((r) => plantillaRequisito(emprendimiento, r))}</ul>

      <h4>Productos</h4>
      <ul class="lista">${emprendimiento.productos.map((p) => plantillaProducto(emprendimiento, p))}</ul>
      <form class="en-linea" data-accion="agregarProducto" data-emprendimiento="${emprendimiento.id}">
        ${camposProducto()}
        <button class="boton boton--chico">Agregar</button>
      </form>

      ${emprendimiento.postulaciones.length ? html`
        <h4>Mis postulaciones</h4>
        <ul class="lista">${emprendimiento.postulaciones.map((p) => plantillaPostulacion(p, ferias))}</ul>` : ""}
    </article>
  `;
}

function plantillaFeria(feria, emprendimientos) {
  const disponibles = emprendimientos.filter((e) => !yaSePostulo(e, feria));
  const sinEmprendimientos = emprendimientos.length === 0;
  return html`
    <article class="tarjeta feria">
      <header class="tarjeta__encabezado"><h3>${feria.nombre}</h3>${etiquetaEstado(feria.estado)}</header>
      <p class="meta"><span>${icono("ubicacion")} ${feria.lugar}</span><span>${icono("calendario")} ${formatearFecha(feria.fecha)}</span></p>
      <p class="cupo">${icono("puestos")} Puestos ocupados: <strong>${feria.puestos_ocupados} / ${feria.cupo_puestos}</strong></p>
      ${disponibles.length ? html`
        <form class="en-linea" data-accion="postular" data-feria="${feria.id}">
          <select name="emprendimiento" aria-label="Emprendimiento a postular">
            ${disponibles.map((e) => html`<option value="${e.id}">${e.nombre}</option>`)}
          </select>
          <button class="boton boton--chico boton--primario">Postularme</button>
        </form>` : html`<p class="sutil">${sinEmprendimientos ? "Registrá un emprendimiento para postularte." : "Ya te postulaste a esta feria."}</p>`}
    </article>
  `;
}

function plantilla({ emprendimientos, requisitos, ferias }) {
  const abiertas = ferias.filter((f) => f.estado === "abierta");
  return html`
    <section>
      <h2>Mis emprendimientos</h2>
      ${emprendimientos.length ? "" : html`<p class="sutil">Todavía no registraste ningún emprendimiento.</p>`}
      <div class="grilla">${emprendimientos.map((e) => plantillaEmprendimiento(e, requisitos, ferias))}</div>

      <details class="tarjeta" ${emprendimientos.length ? "" : html`open`}>
        <summary>${icono("agregar")} Registrar un emprendimiento</summary>
        <form data-accion="crearEmprendimiento" class="formulario">
          ${camposEmprendimiento()}
          <button class="boton boton--primario">Registrar</button>
        </form>
      </details>
    </section>

    <section>
      <h2>Ferias con inscripción abierta</h2>
      ${abiertas.length ? "" : html`<p class="sutil">No hay ferias abiertas por ahora.</p>`}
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
        (await confirmar("¿Quitar este producto?", "Quitar")) &&
        intentar(() => api.emprendimientos.quitarProducto(emprendimiento, producto), "Producto quitado"),
      presentar: ({ emprendimiento, requisito }, formulario) =>
        intentar(() => api.emprendimientos.presentarRequisito(emprendimiento, Number(requisito), datosDelFormulario(formulario).comentario || null), "Requisito presentado"),
      volverAPresentar: ({ emprendimiento, requisito }, formulario) =>
        intentar(() => api.emprendimientos.volverAPresentar(emprendimiento, Number(requisito), datosDelFormulario(formulario).comentario || null), "Requisito presentado de nuevo"),
      postular: ({ feria }, formulario) =>
        intentar(() => api.ferias.postular(feria, Number(datosDelFormulario(formulario).emprendimiento)), "Postulación enviada: queda pendiente de aprobación"),
      darDeBaja: async ({ postulacion }) =>
        (await confirmar("¿Seguro que querés darte de baja de esta feria?", "Darme de baja")) &&
        intentar(() => api.postulaciones.darDeBaja(postulacion), "Te diste de baja"),
    },
    refrescar,
  );
  return refrescar();
}
