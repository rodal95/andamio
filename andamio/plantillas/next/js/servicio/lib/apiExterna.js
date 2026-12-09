// guía: El puente con la API (Django, FastAPI o Express): lo usan las rutas de app/api/.
/**
 * La API está en otro servidor (API_URL en el .env). Las páginas no le hablan directo: le
 * hablan a /api/ de esta app, y el servidor de Next.js reenvía cada pedido a la API. Así:
 * - el token del login queda en una cookie httpOnly, que el JavaScript de la página no puede
 *   leer, y acá se convierte en el encabezado Authorization: Bearer <token>;
 * - la API no necesita CORS (los pedidos le llegan desde el servidor, no del navegador).
 */

// Solo del servidor (no empieza con NEXT_PUBLIC_): el navegador no la ve ni la necesita.
const API_URL = (process.env.API_URL ?? process.env.NEXT_PUBLIC_API_URL ?? '@@api_por_defecto@@').replace(/\/+$/, '');

/** El nombre de la cookie con el token de acceso. */
export const COOKIE = 'sesion';

// Lo que dura el token de acceso de la API (60 minutos): la cookie dura lo mismo.
const DURACION = 60 * 60;

/**
 * El Set-Cookie de la sesión. HttpOnly: el JavaScript de la página no la ve. SameSite=Lax: no
 * viaja en los pedidos que arma otro sitio (protege de CSRF). Secure (con https): solo viaja cifrada.
 * @param {string} token
 * @param {Request} request
 */
export function cookieDeSesion(token, request) {
  const segura = esHttps(request) ? '; Secure' : '';
  return `${COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${DURACION}${segura}`;
}

/** El Set-Cookie que borra la cookie de la sesión (salir). */
export function cookieBorrada() {
  return `${COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0`;
}

/**
 * Si la página se abrió con https (detrás de un proxy, como Railway, lo dice X-Forwarded-Proto).
 * @param {Request} request
 */
function esHttps(request) {
  return (request.headers.get('x-forwarded-proto') ?? new URL(request.url).protocol.replace(':', '')) === 'https';
}

/** @param {Request} request @returns {string | undefined} */
function tokenDeLaCookie(request) {
  // Las cookies llegan juntas: "sesion=eyJ...; otra=1".
  for (const cookie of (request.headers.get('cookie') ?? '').split(';')) {
    const [nombre, ...valor] = cookie.trim().split('=');
    if (nombre === COOKIE && valor.length) return valor.join('=');
  }
  return undefined;
}

/**
 * La ruta en la API: /api/productos/3 -> /productos/3/ (con barra al final, como las de andamio).
 * @param {Request} request
 */
function rutaEnLaApi(request) {
  const url = new URL(request.url);
  const ruta = url.pathname.replace(/^\/api/, '').replace(/\/?$/, '/');
  return ruta + url.search;
}

/**
 * Si el pedido viene de otro sitio (un formulario o un script de otra página): no se reenvía.
 * @param {Request} request
 */
function deOtroSitio(request) {
  const origen = request.headers.get('origin');
  // El host con el que se abrió la página (detrás de un proxy, X-Forwarded-Host).
  const host = request.headers.get('x-forwarded-host') ?? request.headers.get('host');
  if (origen === null) return false; // el navegador no lo manda en los pedidos de la misma página
  try {
    return new URL(origen).host !== host;
  } catch {
    return true; // "null" (una página sin dirección, como un archivo): de otro sitio
  }
}

/**
 * Reenvía el pedido a la API (la misma ruta, sin /api) con el token de la cookie, y devuelve
 * su respuesta tal cual (el estado y el JSON: 200, 201, 400 con los errores, 401, 404...).
 * @param {Request} request
 * @param {string} [ruta] la ruta en la API (si no, la del pedido sin /api)
 * @returns {Promise<Response>}
 */
export async function pedirALaApi(request, ruta = rutaEnLaApi(request)) {
  if (!['GET', 'HEAD'].includes(request.method) && deOtroSitio(request)) {
    return Response.json({ detail: 'Pedido de otro sitio: no se acepta.' }, { status: 403 });
  }
  const cabeceras = new Headers({ Accept: 'application/json' });
  const tipo = request.headers.get('content-type');
  if (tipo) cabeceras.set('Content-Type', tipo);
  const token = tokenDeLaCookie(request);
  if (token) cabeceras.set('Authorization', `Bearer ${token}`);
  // La IP de quien pide, para los límites de la API (registro y login; en la API, NUM_PROXIES=1):
  // X-Real-IP, que el proxy de Railway pisa con la IP real. X-Forwarded-For no se reenvía:
  // Railway lo pasa tal como lo manda quien pide, así que se puede inventar.
  const ip = request.headers.get('x-real-ip')?.trim();
  if (ip) cabeceras.set('X-Real-IP', ip);
  // Si la página se abrió con https, se le avisa a la API: por la red privada de Railway el pedido
  // le llega por http, y con DEBUG=False Django redirigiría a https lo que cree que llegó por http.
  if (esHttps(request)) cabeceras.set('X-Forwarded-Proto', 'https');
  let respuesta;
  try {
    respuesta = await fetch(`${API_URL}${ruta}`, {
      method: request.method,
      headers: cabeceras,
      body: ['GET', 'HEAD'].includes(request.method) ? undefined : await request.text(),
      cache: 'no-store',
      redirect: 'manual',
    });
  } catch {
    // guía: El detalle técnico (la dirección) va al log del servidor, no a la página.
    console.error(`No se pudo conectar con la API (${API_URL}${ruta}). ¿Está en marcha?`);
    return Response.json({ detail: 'No se pudo conectar con la API. Probá de nuevo en un rato.' }, { status: 502 });
  }
  // 204 (eliminar) no lleva contenido.
  const cuerpo = [204, 304].includes(respuesta.status) ? null : await respuesta.arrayBuffer();
  const respuestaTipo = respuesta.headers.get('content-type');
  return new Response(cuerpo, { status: respuesta.status, headers: respuestaTipo ? { 'Content-Type': respuestaTipo } : {} });
}
