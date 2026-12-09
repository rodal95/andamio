/** Tests del login (app/api/token, registro, yo y salir). Ejecutalos con: npm test */
import assert from 'node:assert/strict';
import { beforeEach, test } from 'node:test';

// Los tests firman tokens: con el .env, o una clave solo para los tests si no está.
try {
  process.loadEnvFile();
} catch {
  // sin .env
}
process.env.SECRET_KEY ||= 'clave-solo-para-los-tests';
process.env.DATABASE_URL = process.env.TEST_DATABASE_URL || 'file:./test.db'; // antes de cargar la conexión (como en tests/api)
const { prisma } = await import('../lib/db.js');
const { numProxies, reiniciarTodos } = await import('../lib/limites.js');
const RUTAS = {
  '/api/registro/': await import('../app/api/registro/route.js'),
  '/api/token/': await import('../app/api/token/route.js'),
  '/api/token/refresh/': await import('../app/api/token/refresh/route.js'),
  '/api/yo/': await import('../app/api/yo/route.js'),
  '/api/salir/': await import('../app/api/salir/route.js'),
};

/**
 * Llama a la función de la ruta (GET o POST) como lo hace Next.js, sin levantar el servidor.
 * @param {'GET' | 'POST'} metodo
 * @param {keyof typeof RUTAS} ruta
 * @param {{ datos?: unknown, token?: string, cookie?: string, encabezados?: Record<string, string> }} [opciones]
 */
async function pedir(metodo, ruta, { datos, token, cookie, encabezados = {} } = {}) {
  /** @type {(request: Request) => Promise<Response>} */
  const funcion = RUTAS[ruta][metodo];
  /** @type {Record<string, string>} */
  const headers = { ...encabezados };
  if (datos !== undefined) headers['Content-Type'] = 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  if (cookie) headers.Cookie = cookie;
  const body = datos === undefined ? undefined : JSON.stringify(datos);
  const respuesta = await funcion(new Request(`http://localhost${ruta}`, { method: metodo, headers, body }));
  const texto = await respuesta.text();
  return { status: respuesta.status, datos: texto ? JSON.parse(texto) : null, cookie: respuesta.headers.get('set-cookie') ?? '' };
}

const USUARIO = { username: 'ana', email: 'ana@ejemplo.com', password: 'una-clave-larga-123' };

const NOMBRES = ['ana', 'beto', ...Array.from({ length: 10 }, (_, numero) => `ana${numero}`)];

beforeEach(async () => {
  // Los límites de intentos se cuentan en la memoria: cada test empieza de cero, sin proxy.
  reiniciarTodos();
  process.env.NUM_PROXIES = '0'; // aunque se corran en Railway
  await prisma.usuario.deleteMany({ where: { username: { in: NOMBRES } } });
});

async function registrar() {
  const res = await pedir('POST', '/api/registro/', { datos: USUARIO });
  assert.equal(res.status, 201, JSON.stringify(res.datos));
  return res.datos;
}

const ingresar = (password = USUARIO.password) => pedir('POST', '/api/token/', { datos: { username: 'ana', password } });
/** @param {Record<string, string>} [encabezados] */
const intentar = (encabezados = {}, password = 'otra', username = 'ana') =>
  pedir('POST', '/api/token/', { datos: { username, password }, encabezados });
/**
 * @param {Record<string, string>} encabezados
 * @param {string} username
 */
const registrarDesde = (encabezados, username) =>
  pedir('POST', '/api/registro/', { datos: { ...USUARIO, username }, encabezados });

test('registro', async () => {
  const usuario = await registrar();
  assert.equal(usuario.username, 'ana');
  assert.equal('password' in usuario || 'passwordHash' in usuario, false);
});

test('el registro rechaza una clave débil y un usuario repetido', async () => {
  const debil = await pedir('POST', '/api/registro/', { datos: { ...USUARIO, password: '123' } });
  assert.equal(debil.status, 400);
  assert.ok('password' in debil.datos);
  await registrar();
  const repetido = await pedir('POST', '/api/registro/', { datos: USUARIO });
  assert.equal(repetido.status, 400);
  assert.ok('username' in repetido.datos);
});

test('ingresar devuelve los tokens y deja la cookie httpOnly', async () => {
  await registrar();
  const res = await ingresar();
  assert.equal(res.status, 200);
  assert.ok(res.datos.access && res.datos.refresh);
  assert.match(res.cookie, /^sesion=[^;]+; .*HttpOnly/);
});

test('ingresar con la clave incorrecta', async () => {
  await registrar();
  const res = await ingresar('otra');
  assert.equal(res.status, 401);
  assert.equal(res.cookie, '');
});

test('un usuario que no existe o desactivado no ingresa', async () => {
  // guía: Las dos respuestas son iguales (y tardan lo mismo): no dan pistas de qué usuarios existen.
  assert.equal((await ingresar()).status, 401);
  await registrar();
  await prisma.usuario.update({ where: { username: 'ana' }, data: { activo: false } });
  assert.equal((await ingresar()).status, 401);
});

test('yo, con el token, con la cookie y sin sesión', async () => {
  await registrar();
  assert.equal((await pedir('GET', '/api/yo/')).status, 401);
  const { datos, cookie } = await ingresar();
  assert.equal((await pedir('GET', '/api/yo/', { token: datos.access })).datos.username, 'ana');
  assert.equal((await pedir('GET', '/api/yo/', { cookie: cookie.split(';')[0] })).datos.username, 'ana');
  assert.equal((await pedir('GET', '/api/yo/', { token: 'no-es-un-token' })).status, 401);
});

test('renovar el token', async () => {
  await registrar();
  const { access, refresh } = (await ingresar()).datos;
  const res = await pedir('POST', '/api/token/refresh/', { datos: { refresh } });
  assert.equal(res.status, 200);
  assert.ok(res.datos.access);
  // El de acceso no sirve para renovar.
  assert.equal((await pedir('POST', '/api/token/refresh/', { datos: { refresh: access } })).status, 401);
});

test('salir borra la cookie', async () => {
  const res = await pedir('POST', '/api/salir/');
  assert.equal(res.status, 204);
  assert.match(res.cookie, /^sesion=; .*Max-Age=0/);
});

test('ingresar tiene un límite de intentos por IP', async () => {
  await registrar();
  // Entrar bien no cuenta: muchas personas desde la misma red (un aula) no se bloquean.
  for (let i = 0; i < 6; i++) assert.equal((await intentar({}, USUARIO.password)).status, 200);
  for (let i = 0; i < 5; i++) assert.equal((await intentar()).status, 401);
  const res = await intentar();
  assert.equal(res.status, 429);
  assert.match(res.datos.detail, /Demasiados intentos/);
  // Bloqueado, ni con la contraseña correcta; inventar X-Forwarded-For o X-Real-IP no sirve.
  assert.equal((await intentar({}, USUARIO.password)).status, 429);
  assert.equal((await intentar({ 'X-Forwarded-For': '1.2.3.4' })).status, 429);
  assert.equal((await intentar({ 'X-Real-IP': '1.2.3.4' })).status, 429);
});

test('detrás de Railway, ingresar cuenta por X-Real-IP', async () => {
  process.env.NUM_PROXIES = '1';
  for (let i = 0; i < 5; i++) {
    assert.equal((await intentar({ 'X-Forwarded-For': `5.5.5.${i}`, 'X-Real-IP': '200.1.1.1' })).status, 401);
  }
  assert.equal((await intentar({ 'X-Forwarded-For': '5.5.5.99', 'X-Real-IP': '200.1.1.1' })).status, 429);
  // Otra IP real cuenta aparte.
  assert.equal((await intentar({ 'X-Real-IP': '200.1.1.2' })).status, 401);
});

test('ingresar tiene un límite de intentos por cuenta', async () => {
  await registrar();
  process.env.NUM_PROXIES = '1';
  // Cada intento desde otra IP: el límite por IP no alcanza, el de la cuenta sí.
  for (let i = 0; i < 20; i++) assert.equal((await intentar({ 'X-Real-IP': `200.1.2.${i}` })).status, 401);
  assert.equal((await intentar({ 'X-Real-IP': '200.1.3.1' }, USUARIO.password, 'ANA')).status, 429);
  // Otra cuenta, desde una IP nueva, sí puede.
  await registrarDesde({ 'X-Real-IP': '200.1.3.9' }, 'beto');
  assert.equal((await intentar({ 'X-Real-IP': '200.1.3.2' }, USUARIO.password, 'beto')).status, 200);
});

test('el registro tiene un límite por IP', async () => {
  process.env.NUM_PROXIES = '1';
  for (let i = 0; i < 10; i++) {
    const res = await registrarDesde({ 'X-Real-IP': '200.1.1.1', 'X-Forwarded-For': `5.5.5.${i}` }, `ana${i}`);
    assert.equal(res.status, 201, JSON.stringify(res.datos));
  }
  const falsa = await registrarDesde({ 'X-Real-IP': '200.1.1.1', 'X-Forwarded-For': '9.9.9.9' }, 'beto');
  assert.equal(falsa.status, 429);
  assert.match(falsa.datos.detail, /demasiadas cuentas/);
  // Otra IP real sí puede.
  assert.equal((await registrarDesde({ 'X-Real-IP': '200.1.1.2' }, 'beto')).status, 201);
});

test('sin proxy, X-Real-IP no cuenta: todos los pedidos van juntos', async () => {
  for (let i = 0; i < 10; i++) await registrarDesde({ 'X-Real-IP': `200.1.1.${i}` }, `ana${i}`);
  assert.equal((await registrarDesde({ 'X-Real-IP': '200.1.1.99' }, 'beto')).status, 429);
});

test('NUM_PROXIES por defecto: 1 en Railway, 0 en otro lado, y manda la variable', () => {
  assert.equal(numProxies({}), 0);
  assert.equal(numProxies({ RAILWAY_ENVIRONMENT_NAME: 'production' }), 1);
  assert.equal(numProxies({ RAILWAY_ENVIRONMENT_NAME: 'production', NUM_PROXIES: '0' }), 0);
  assert.equal(numProxies({ NUM_PROXIES: '1' }), 1);
});
