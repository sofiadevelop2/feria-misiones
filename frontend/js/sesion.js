// Guarda el token y los datos del usuario en localStorage.
// Es el único módulo que toca localStorage.

const CLAVE_TOKEN = "feria_token";
const CLAVE_USUARIO = "feria_usuario";

export const sesion = {
  iniciar(token, usuario) {
    localStorage.setItem(CLAVE_TOKEN, token);
    localStorage.setItem(CLAVE_USUARIO, JSON.stringify(usuario));
  },

  token() {
    return localStorage.getItem(CLAVE_TOKEN);
  },

  usuario() {
    const guardado = localStorage.getItem(CLAVE_USUARIO);
    return guardado ? JSON.parse(guardado) : null;
  },

  estaIniciada() {
    return this.token() !== null && this.usuario() !== null;
  },

  cerrar() {
    localStorage.removeItem(CLAVE_TOKEN);
    localStorage.removeItem(CLAVE_USUARIO);
  },
};
