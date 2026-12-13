// Vista de acceso: iniciar sesión o crear una cuenta de emprendedor.

import { api } from "../api.js";
import { icono } from "../iconos.js";
import { sesion } from "../sesion.js";
import { avisar, conectarAcciones, datosDelFormulario, html, intentar, renderizar } from "../ui.js";

const PASOS = [
  { titulo: "Registrá tu emprendimiento", detalle: "Cargá los datos y tus productos." },
  { titulo: "Presentá la documentación", detalle: "La organización la revisa y la valida." },
  { titulo: "Postulate a una feria", detalle: "Elegí entre las ferias con inscripción abierta." },
  { titulo: "Seguí tu postulación", detalle: "Aprobada o en lista de espera, siempre a la vista." },
];

const PANELES = [
  { id: "ingresar", titulo: "Iniciar sesión" },
  { id: "registro", titulo: "Crear cuenta" },
];

function campoContrasena(autocompletar, ayuda = "") {
  return html`
    <label>Contraseña ${ayuda ? html`<small>${ayuda}</small>` : ""}
      <span class="campo-contrasena">
        <input name="password" type="password" required ${autocompletar === "new-password" ? html`minlength="8"` : ""} autocomplete="${autocompletar}">
        <button type="button" class="campo-contrasena__boton" data-accion="alternarContrasena" aria-label="Mostrar contraseña" aria-pressed="false">${icono("ojo")}</button>
      </span>
    </label>
  `;
}

function plantilla() {
  return html`
    <section class="acceso">
      <div class="acceso__presentacion">
        <div class="acceso__portada">
          <p class="chip">Ferias de emprendedores · Misiones</p>
          <h1>Inscripción a ferias, simple y en un solo lugar</h1>
          <p class="acceso__bajada">Registrá tu emprendimiento, presentá la documentación requerida y consultá el estado de cada postulación.</p>
          <img class="acceso__ilustracion" src="img/feria.svg" alt="" width="360" height="250">
        </div>
        <ol class="pasos">
          ${PASOS.map((paso) => html`<li><strong>${paso.titulo}</strong><span>${paso.detalle}</span></li>`)}
        </ol>
      </div>

      <div class="acceso__panel tarjeta">
        <div class="segmentado" role="tablist" aria-label="Acceso">
          ${PANELES.map((panel, i) => html`
            <button type="button" role="tab" class="segmentado__opcion" data-accion="mostrarPanel" data-panel="${panel.id}"
                    aria-selected="${i === 0 ? "true" : "false"}">${panel.titulo}</button>`)}
        </div>

        <form class="formulario" data-accion="iniciarSesion" data-contenido="ingresar">
          <div class="acceso__titulo">
            <h2>Te damos la bienvenida</h2>
            <p class="sutil">Ingresá con tu correo electrónico y tu contraseña.</p>
          </div>
          <label>Correo electrónico <input name="email" type="email" required autocomplete="username" placeholder="nombre@correo.com"></label>
          ${campoContrasena("current-password")}
          <button type="submit" class="boton boton--primario boton--ancho">Iniciar sesión</button>
          <p class="separador">o</p>
          <button type="button" class="boton boton--oscuro boton--ancho" data-accion="mostrarPanel" data-panel="registro">Crear una cuenta</button>
        </form>

        <form class="formulario" data-accion="registrarse" data-contenido="registro" hidden>
          <div class="acceso__titulo">
            <h2>Creá tu cuenta</h2>
            <p class="sutil">Las cuentas nuevas son para emprendedores. El acceso de la organización lo gestiona el equipo organizador.</p>
          </div>
          <label>Nombre y apellido <input name="nombre" required minlength="2" autocomplete="name"></label>
          <label>Correo electrónico <input name="email" type="email" required autocomplete="email" placeholder="nombre@correo.com"></label>
          ${campoContrasena("new-password", "Al menos 8 caracteres")}
          <button type="submit" class="boton boton--primario boton--ancho">Crear cuenta</button>
          <p class="sutil centrado">¿Ya tenés una cuenta?
            <button type="button" class="enlace" data-accion="mostrarPanel" data-panel="ingresar">Iniciá sesión</button>
          </p>
        </form>
      </div>
    </section>
  `;
}

async function entrar(email, password) {
  const respuesta = await intentar(() => api.auth.login(email, password));
  if (!respuesta) return;
  sesion.iniciar(respuesta.access_token, null);
  const usuario = await intentar(() => api.auth.yo());
  if (!usuario) return;
  sesion.iniciar(respuesta.access_token, usuario);
  location.hash = "#/inicio";
}

function mostrarPanel(contenedor, panel) {
  for (const pestania of contenedor.querySelectorAll(".segmentado [data-panel]")) {
    pestania.setAttribute("aria-selected", String(pestania.dataset.panel === panel));
  }
  for (const formulario of contenedor.querySelectorAll("[data-contenido]")) {
    formulario.hidden = formulario.dataset.contenido !== panel;
  }
  contenedor.querySelector(`[data-contenido="${panel}"] input`).focus();
}

function alternarContrasena(boton) {
  const campo = boton.previousElementSibling;
  const visible = campo.type === "password";
  campo.type = visible ? "text" : "password";
  boton.setAttribute("aria-pressed", String(visible));
  boton.setAttribute("aria-label", visible ? "Ocultar contraseña" : "Mostrar contraseña");
  renderizar(boton, icono(visible ? "ojoTachado" : "ojo"));
}

export function montarAcceso(contenedor) {
  renderizar(contenedor, plantilla());
  conectarAcciones(
    contenedor,
    {
      mostrarPanel: async ({ panel }) => {
        mostrarPanel(contenedor, panel);
        return false;
      },
      alternarContrasena: async (_, boton) => {
        alternarContrasena(boton);
        return false;
      },
      iniciarSesion: async (_, formulario) => {
        const { email, password } = datosDelFormulario(formulario);
        await entrar(email, password);
        return false;
      },
      registrarse: async (_, formulario) => {
        const datos = datosDelFormulario(formulario);
        const creado = await intentar(() => api.auth.registrar(datos));
        if (creado) {
          avisar("Tu cuenta fue creada. Iniciando sesión…", "ok");
          await entrar(datos.email, datos.password);
        }
        return false;
      },
    },
    async () => {},
  );
}
