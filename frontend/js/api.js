// Cliente de la API: el único módulo que hace fetch.
// Las vistas llaman a funciones con nombre (api.ferias.crear(...)),
// nunca arman URLs ni encabezados por su cuenta.

import { sesion } from "./sesion.js";

const BASE = "/api";

export class ErrorApi extends Error {
  constructor(mensaje, codigo) {
    super(mensaje);
    this.codigo = codigo;
  }
}

// FastAPI devuelve "detail" como texto (nuestros errores)
// o como lista de errores de validación (422).
function mensajeDeError(cuerpo, codigo) {
  const detalle = cuerpo?.detail ?? cuerpo?.error;
  if (Array.isArray(detalle)) {
    return detalle.map((e) => `${e.loc.at(-1)}: ${e.msg}`).join(" · ");
  }
  if (codigo === 429) return "Demasiados intentos. Esperá un minuto y probá de nuevo.";
  return detalle ?? `Error ${codigo}`;
}

async function pedir(metodo, ruta, { json, formulario } = {}) {
  const encabezados = {};
  let cuerpo;
  if (json !== undefined) {
    encabezados["Content-Type"] = "application/json";
    cuerpo = JSON.stringify(json);
  } else if (formulario !== undefined) {
    cuerpo = new URLSearchParams(formulario);
  }
  const token = sesion.token();
  if (token) encabezados.Authorization = `Bearer ${token}`;

  const respuesta = await fetch(BASE + ruta, { method: metodo, headers: encabezados, body: cuerpo });
  const texto = await respuesta.text();
  const datos = texto ? JSON.parse(texto) : null;

  if (respuesta.status === 401 && token) {
    // Token vencido o inválido: se cierra la sesión y se vuelve al login.
    sesion.cerrar();
    location.hash = "#/login";
  }
  if (!respuesta.ok) throw new ErrorApi(mensajeDeError(datos, respuesta.status), respuesta.status);
  return datos;
}

const get = (ruta) => pedir("GET", ruta);
const post = (ruta, json) => pedir("POST", ruta, { json });
const put = (ruta, json) => pedir("PUT", ruta, { json });
const borrar = (ruta) => pedir("DELETE", ruta);
const conFiltro = (ruta, estado) => (estado ? `${ruta}?estado=${encodeURIComponent(estado)}` : ruta);

export const api = {
  auth: {
    login: (email, password) =>
      pedir("POST", "/auth/login", { formulario: { username: email, password } }),
    registrar: (datos) => post("/auth/registro", datos),
    yo: () => get("/auth/yo"),
  },

  requisitos: {
    listar: () => get("/requisitos"),
    crear: (datos) => post("/requisitos", datos),
    editar: (id, datos) => put(`/requisitos/${id}`, datos),
    eliminar: (id) => borrar(`/requisitos/${id}`),
  },

  emprendimientos: {
    mios: () => get("/emprendimientos/mios"),
    listar: () => get("/emprendimientos"),
    crear: (datos) => post("/emprendimientos", datos),
    editar: (id, datos) => put(`/emprendimientos/${id}`, datos),
    productos: (id) => get(`/emprendimientos/${id}/productos`),
    agregarProducto: (id, datos) => post(`/emprendimientos/${id}/productos`, datos),
    editarProducto: (id, productoId, datos) => put(`/emprendimientos/${id}/productos/${productoId}`, datos),
    quitarProducto: (id, productoId) => borrar(`/emprendimientos/${id}/productos/${productoId}`),
    presentaciones: (id) => get(`/emprendimientos/${id}/requisitos`),
    presentarRequisito: (id, requisitoId, comentario) =>
      post(`/emprendimientos/${id}/requisitos`, { requisito_id: requisitoId, comentario }),
    volverAPresentar: (id, requisitoId, comentario) =>
      put(`/emprendimientos/${id}/requisitos/${requisitoId}`, { requisito_id: requisitoId, comentario }),
    validarRequisito: (id, requisitoId) =>
      post(`/emprendimientos/${id}/requisitos/${requisitoId}/validar`),
    observarRequisito: (id, requisitoId, motivo) =>
      post(`/emprendimientos/${id}/requisitos/${requisitoId}/observar`, { motivo }),
    postulaciones: (id) => get(`/emprendimientos/${id}/postulaciones`),
  },

  ferias: {
    listar: (estado) => get(conFiltro("/ferias", estado)),
    crear: (datos) => post("/ferias", datos),
    editar: (id, datos) => put(`/ferias/${id}`, datos),
    cerrar: (id) => post(`/ferias/${id}/cerrar`),
    cancelar: (id) => post(`/ferias/${id}/cancelar`),
    postular: (feriaId, emprendimientoId) =>
      post(`/ferias/${feriaId}/postulaciones`, { emprendimiento_id: emprendimientoId }),
    postulaciones: (feriaId, estado) => get(conFiltro(`/ferias/${feriaId}/postulaciones`, estado)),
  },

  postulaciones: {
    aprobar: (id) => post(`/postulaciones/${id}/aprobar`),
    rechazar: (id) => post(`/postulaciones/${id}/rechazar`),
    darDeBaja: (id) => post(`/postulaciones/${id}/baja`),
  },
};
