// Punto de entrada: decide qué vista mostrar según la dirección (#/...).
//
// Rutas:
//   #/login                  -> acceso (login y registro)
//   #/inicio                 -> redirige según el rol del usuario
//   #/emprendedor            -> vista del emprendedor
//   #/organizador/<pestaña>  -> vista del organizador

import { sesion } from "./sesion.js";
import { montarAcceso } from "./vistas/acceso.js";
import { montarEmprendedor } from "./vistas/emprendedor.js";
import { montarOrganizador } from "./vistas/organizador.js";

const RUTA_POR_ROL = {
  emprendedor: "#/emprendedor",
  organizador: "#/organizador/revisar",
};

const VISTAS = {
  login: { montar: montarAcceso, rol: null },
  emprendedor: { montar: montarEmprendedor, rol: "emprendedor" },
  organizador: { montar: montarOrganizador, rol: "organizador" },
};

function rutaActual() {
  const [nombre = "inicio", parametro] = location.hash.replace(/^#\/?/, "").split("/");
  return { nombre, parametro };
}

// Devuelve a dónde hay que redirigir, o null si la ruta se puede mostrar.
function redireccion({ nombre }) {
  const usuario = sesion.usuario();
  if (!sesion.estaIniciada()) return nombre === "login" ? null : "#/login";
  const vista = VISTAS[nombre];
  if (!vista || vista.rol !== usuario.rol) return RUTA_POR_ROL[usuario.rol];
  return null;
}

function mostrarUsuario() {
  const usuario = sesion.estaIniciada() ? sesion.usuario() : null;
  document.getElementById("usuario").hidden = !usuario;
  if (!usuario) return;
  document.getElementById("usuario-nombre").textContent = usuario.nombre;
  document.getElementById("usuario-rol").textContent = usuario.rol;
}

// Cada navegación usa un contenedor nuevo: así los listeners de la vista
// anterior desaparecen con ella y no se acumulan.
function contenedorNuevo() {
  const contenedor = document.createElement("div");
  contenedor.innerHTML = '<p class="cargando">Cargando…</p>';
  document.getElementById("app").replaceChildren(contenedor);
  return contenedor;
}

function navegar() {
  const ruta = rutaActual();
  const destino = redireccion(ruta);
  if (destino) {
    location.hash = destino;
    return;
  }
  mostrarUsuario();
  VISTAS[ruta.nombre].montar(contenedorNuevo(), ruta.parametro);
}

document.getElementById("cerrar-sesion").addEventListener("click", () => {
  sesion.cerrar();
  location.hash = "#/login";
});

window.addEventListener("hashchange", navegar);
navegar();
