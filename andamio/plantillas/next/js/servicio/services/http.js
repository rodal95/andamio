/**
 * Funciones para hablar con la API.
 *
 * Los pedidos van a /api/ de esta misma app, nunca directo a otro servidor. Si la API es otra
 * (Django, FastAPI o Express), app/api/[...ruta]/route los reenvía desde el servidor de Next.js
 * a la dirección de API_URL (.env) y, si alguien ingresó, les suma el token del login. El token
 * viaja en una cookie httpOnly: el JavaScript de la página nunca lo ve, así que un script ajeno
 * que se cuele en la página no lo puede robar.
 */

export const API_URL = '/api';

/** Error que devuelve la API (ej.: 400 con los errores de validación de cada campo). */
export class ErrorApi extends Error {
  /**
   * @param {number} estado código HTTP (400, 404, 500...)
   * @param {unknown} detalle lo que respondió la API
   */
  constructor(estado, detalle) {
    // Si la API explica el error (detail), ese es el mensaje: "Las credenciales... no se proveyeron."
    const explicacion = detalle && typeof detalle === 'object' && 'detail' in detalle ? String(detalle.detail) : '';
    super(explicacion || `La API respondió con el error ${estado}`);
    this.estado = estado;
    this.detalle = detalle;
  }
}

/** @type {(() => void) | null} */
let alVencer = null;

/**
 * Qué hacer si la API responde 401 (sin sesión, o el token venció o no es válido).
 * Lo usa la sesión del login (sesion/): la cierra y vuelve a pedir el ingreso.
 * @param {() => void} funcion
 */
export function alVencerLaSesion(funcion) {
  alVencer = funcion;
}

/**
 * @param {string} metodo GET, POST, PUT, PATCH o DELETE
 * @param {string} ruta por ejemplo '/productos/'
 * @param {unknown} [datos] lo que se envía como JSON
 */
async function pedir(metodo, ruta, datos) {
  let respuesta;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      method: metodo,
      headers: datos === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: datos === undefined ? undefined : JSON.stringify(datos),
    });
  } catch {
    // Sin respuesta: el servidor de Next.js no está en marcha o no hay conexión.
    throw new ErrorApi(0, { detail: 'No se pudo conectar con el servidor. ¿Está en marcha?' });
  }
  if (respuesta.status === 401) {
    // Sin sesión, o venció (el token dura 60 minutos): se avisa a la sesión.
    alVencer?.();
  }
  if (!respuesta.ok) {
    const detalle = await respuesta.json().catch(() => null);
    throw new ErrorApi(respuesta.status, detalle);
  }
  // DELETE (y salir) responden 204: sin contenido.
  if (respuesta.status === 204) {
    return undefined;
  }
  return respuesta.json();
}

export const http = {
  /** @param {string} ruta */
  get: (ruta) => pedir('GET', ruta),
  /** @param {string} ruta @param {unknown} datos */
  post: (ruta, datos) => pedir('POST', ruta, datos),
  /** @param {string} ruta @param {unknown} datos */
  put: (ruta, datos) => pedir('PUT', ruta, datos),
  /** @param {string} ruta @param {unknown} datos */
  patch: (ruta, datos) => pedir('PATCH', ruta, datos),
  /** @param {string} ruta */
  delete: (ruta) => pedir('DELETE', ruta),
};
