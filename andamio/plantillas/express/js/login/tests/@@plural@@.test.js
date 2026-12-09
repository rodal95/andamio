/** Tests del login con JWT. Ejecutalos con: npm test */
import assert from 'node:assert/strict';
import { after, beforeEach, test } from 'node:test';
import { api, prisma, usarToken } from './api.js';

// Después de ./api (que elige la base de los tests): los límites de intentos y la app.
const { ajustes, reiniciarTodos } = await import('../src/@@plural@@/limites.js');
const { numProxies } = await import('../src/config.js');
const { app } = await import('../src/app.js');

const USUARIO = { username: 'ana', email: 'ana@ejemplo.com', password: 'una-clave-larga-123' };
const NOMBRES = ['ana', 'beto', ...Array.from({ length: 10 }, (_, numero) => `ana${numero}`)];

beforeEach(async () => {
  usarToken(null);
  // Los límites de intentos se cuentan en la memoria: cada test empieza de cero, sin proxy.
  reiniciarTodos();
  ajustes.numProxies = 0;
  await prisma.usuario.deleteMany({ where: { username: { in: NOMBRES } } });
});

// Otro servidor con la misma app, para mandar los encabezados que pone un proxy (X-Real-IP).
const servidor = app.listen(0);
await new Promise((listo) => servidor.once('listening', listo));
const direccion = servidor.address();
const base = `http://127.0.0.1:${typeof direccion === 'object' && direccion ? direccion.port : 0}`;
after(() => servidor.close());

/**
 * @param {Record<string, string>} encabezados
 * @param {string} ruta
 * @param {unknown} datos
 */
async function postCon(encabezados, ruta, datos) {
  const respuesta = await fetch(base + ruta, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', ...encabezados },
    body: JSON.stringify(datos),
  });
  return { status: respuesta.status, datos: await respuesta.json(), espera: respuesta.headers.get('retry-after') };
}

/** @param {Record<string, string>} [encabezados] */
const ingresar = (encabezados = {}, password = 'otra', username = 'ana') =>
  postCon(encabezados, '/api/token/', { username, password });

async function registrar() {
  const res = await api.post('/api/registro/', USUARIO);
  assert.equal(res.status, 201, JSON.stringify(res.datos));
  return res.datos;
}

const tokens = (password = USUARIO.password) => api.post('/api/token/', { username: 'ana', password });

test('registro', async () => {
  const usuario = await registrar();
  assert.equal(usuario.username, 'ana');
  assert.equal('password' in usuario || 'passwordHash' in usuario, false);
});

test('el registro rechaza una clave débil y un usuario repetido', async () => {
  const debil = await api.post('/api/registro/', { ...USUARIO, password: '123' });
  assert.equal(debil.status, 400);
  assert.ok('password' in debil.datos);
  await registrar();
  const repetido = await api.post('/api/registro/', USUARIO);
  assert.equal(repetido.status, 400);
  assert.ok('username' in repetido.datos);
});

test('el login devuelve los tokens', async () => {
  await registrar();
  const res = await tokens();
  assert.equal(res.status, 200);
  assert.ok(res.datos.access && res.datos.refresh);
});

test('login con clave incorrecta', async () => {
  await registrar();
  assert.equal((await tokens('otra')).status, 401);
});

test('un usuario que no existe o desactivado no ingresa', async () => {
  // guía: Las dos respuestas son iguales (y tardan lo mismo): no dan pistas de qué usuarios existen.
  assert.equal((await tokens()).status, 401);
  await registrar();
  await prisma.usuario.update({ where: { username: 'ana' }, data: { activo: false } });
  assert.equal((await tokens()).status, 401);
});

test('yo, con y sin token', async () => {
  await registrar();
  assert.equal((await api.get('/api/yo/')).status, 401);
  usarToken((await tokens()).datos.access);
  const res = await api.get('/api/yo/');
  assert.equal(res.status, 200);
  assert.equal(res.datos.username, 'ana');
  usarToken('no-es-un-token');
  assert.equal((await api.get('/api/yo/')).status, 401);
});

test('renovar el token', async () => {
  await registrar();
  const { access, refresh } = (await tokens()).datos;
  const res = await api.post('/api/token/refresh/', { refresh });
  assert.equal(res.status, 200);
  assert.ok(res.datos.access);
  // El de acceso no sirve para renovar.
  assert.equal((await api.post('/api/token/refresh/', { refresh: access })).status, 401);
});

test('el login tiene un límite de intentos por IP', async () => {
  await registrar();
  // Entrar bien no cuenta: muchas personas desde la misma red (un aula) no se bloquean.
  for (let i = 0; i < 6; i++) assert.equal((await ingresar({}, USUARIO.password)).status, 200);
  for (let i = 0; i < 5; i++) assert.equal((await ingresar()).status, 401);
  const res = await ingresar();
  assert.equal(res.status, 429);
  assert.match(res.datos.detail, /Demasiados intentos/);
  assert.ok(Number(res.espera) > 0);
  // Bloqueado, ni con la contraseña correcta; inventar X-Forwarded-For o X-Real-IP no sirve.
  assert.equal((await ingresar({}, USUARIO.password)).status, 429);
  assert.equal((await ingresar({ 'X-Forwarded-For': '1.2.3.4' })).status, 429);
  assert.equal((await ingresar({ 'X-Real-IP': '1.2.3.4' })).status, 429);
});

test('detrás de Railway, el login cuenta por X-Real-IP', async () => {
  ajustes.numProxies = 1;
  for (let i = 0; i < 5; i++) {
    assert.equal((await ingresar({ 'X-Forwarded-For': `5.5.5.${i}`, 'X-Real-IP': '200.1.1.1' })).status, 401);
  }
  assert.equal((await ingresar({ 'X-Forwarded-For': '5.5.5.99', 'X-Real-IP': '200.1.1.1' })).status, 429);
  // Otra IP real cuenta aparte.
  assert.equal((await ingresar({ 'X-Real-IP': '200.1.1.2' })).status, 401);
});

test('el login tiene un límite de intentos por cuenta', async () => {
  await registrar();
  ajustes.numProxies = 1;
  // Cada intento desde otra IP: el límite por IP no alcanza, el de la cuenta sí.
  for (let i = 0; i < 20; i++) assert.equal((await ingresar({ 'X-Real-IP': `200.1.2.${i}` })).status, 401);
  assert.equal((await ingresar({ 'X-Real-IP': '200.1.3.1' }, USUARIO.password, 'ANA')).status, 429);
  // Otra cuenta, desde una IP nueva, sí puede.
  await postCon({ 'X-Real-IP': '200.1.3.9' }, '/api/registro/', { ...USUARIO, username: 'beto' });
  assert.equal((await ingresar({ 'X-Real-IP': '200.1.3.2' }, USUARIO.password, 'beto')).status, 200);
});

test('el registro tiene un límite por IP', async () => {
  ajustes.numProxies = 1;
  for (let i = 0; i < 10; i++) {
    const res = await postCon({ 'X-Real-IP': '200.1.1.1', 'X-Forwarded-For': `5.5.5.${i}` }, '/api/registro/', { ...USUARIO, username: `ana${i}` });
    assert.equal(res.status, 201, JSON.stringify(res.datos));
  }
  const falsa = await postCon({ 'X-Real-IP': '200.1.1.1', 'X-Forwarded-For': '9.9.9.9' }, '/api/registro/', { ...USUARIO, username: 'beto' });
  assert.equal(falsa.status, 429);
  assert.match(falsa.datos.detail, /demasiadas cuentas/);
  // Otra IP real sí puede.
  assert.equal((await postCon({ 'X-Real-IP': '200.1.1.2' }, '/api/registro/', { ...USUARIO, username: 'beto' })).status, 201);
});

test('sin proxy, X-Real-IP no cuenta: la IP es la de la conexión', async () => {
  for (let i = 0; i < 10; i++) {
    await postCon({ 'X-Real-IP': `200.1.1.${i}` }, '/api/registro/', { ...USUARIO, username: `ana${i}` });
  }
  assert.equal((await postCon({ 'X-Real-IP': '200.1.1.99' }, '/api/registro/', { ...USUARIO, username: 'beto' })).status, 429);
});

test('NUM_PROXIES por defecto: 1 en Railway, 0 en otro lado, y manda la variable', () => {
  assert.equal(numProxies({}), 0);
  assert.equal(numProxies({ RAILWAY_ENVIRONMENT_NAME: 'production' }), 1);
  assert.equal(numProxies({ RAILWAY_ENVIRONMENT_NAME: 'production', NUM_PROXIES: '0' }), 0);
  assert.equal(numProxies({ NUM_PROXIES: '1' }), 1);
});
