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
  readonly estado: number;
  readonly detalle: unknown;

  constructor(estado: number, detalle: unknown) {
    // Si la API explica el error (detail), ese es el mensaje: "Las credenciales... no se proveyeron."
    const explicacion = typeof detalle === 'object' && detalle !== null && 'detail' in detalle ? String(detalle.detail) : '';
    super(explicacion || `La API respondió con el error ${estado}`);
    this.estado = estado;
    this.detalle = detalle;
  }
}

let alVencer: (() => void) | null = null;

/**
 * Qué hacer si la API responde 401 (sin sesión, o el token venció o no es válido).
 * Lo usa la sesión del login (sesion/): la cierra y vuelve a pedir el ingreso.
 */
export function alVencerLaSesion(funcion: () => void): void {
  alVencer = funcion;
}

async function pedir<T>(metodo: string, ruta: string, datos?: unknown): Promise<T> {
  let respuesta: Response;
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
    return undefined as T;
  }
  return (await respuesta.json()) as T;
}

export const http = {
  get: <T>(ruta: string) => pedir<T>('GET', ruta),
  post: <T>(ruta: string, datos: unknown) => pedir<T>('POST', ruta, datos),
  put: <T>(ruta: string, datos: unknown) => pedir<T>('PUT', ruta, datos),
  patch: <T>(ruta: string, datos: unknown) => pedir<T>('PATCH', ruta, datos),
  delete: (ruta: string) => pedir<void>('DELETE', ruta),
};
