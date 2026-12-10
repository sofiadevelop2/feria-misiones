// Vista de acceso: iniciar sesión o registrarse como emprendedor.

import { api } from "../api.js";
import { sesion } from "../sesion.js";
import { avisar, conectarAcciones, datosDelFormulario, html, intentar, renderizar } from "../ui.js";

function plantilla() {
  return html`
    <section class="acceso">
      <div class="acceso__presentacion">
        <h1>FeriaMisiones</h1>
        <p>La inscripción a ferias de emprendedores, sin planillas ni grupos de WhatsApp.</p>
        <ol class="pasos">
          <li>Registrá tu emprendimiento</li>
          <li>Presentá los requisitos</li>
          <li>Esperá la evaluación</li>
          <li>Postulate a las ferias</li>
        </ol>
      </div>

      <div class="acceso__formularios">
        <form class="tarjeta" data-accion="iniciarSesion">
          <h2>Iniciar sesión</h2>
          <label>Email <input name="email" type="email" required autocomplete="username"></label>
          <label>Contraseña <input name="password" type="password" required autocomplete="current-password"></label>
          <button class="boton boton--primario">Entrar</button>
        </form>

        <form class="tarjeta" data-accion="registrarse">
          <h2>¿Sos emprendedor? Registrate</h2>
          <label>Nombre <input name="nombre" required minlength="2"></label>
          <label>Email <input name="email" type="email" required autocomplete="email"></label>
          <label>Contraseña <small>(mínimo 8 caracteres)</small>
            <input name="password" type="password" required minlength="8" autocomplete="new-password">
          </label>
          <button class="boton">Crear cuenta</button>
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

export function montarAcceso(contenedor) {
  renderizar(contenedor, plantilla());
  conectarAcciones(
    contenedor,
    {
      iniciarSesion: async (_, formulario) => {
        const { email, password } = datosDelFormulario(formulario);
        await entrar(email, password);
        return false;
      },
      registrarse: async (_, formulario) => {
        const datos = datosDelFormulario(formulario);
        const creado = await intentar(() => api.auth.registrar(datos));
        if (creado) {
          avisar("¡Cuenta creada! Entrando…", "ok");
          await entrar(datos.email, datos.password);
        }
        return false;
      },
    },
    async () => {},
  );
}
