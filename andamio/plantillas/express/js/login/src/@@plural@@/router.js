// guía: La API del login: registrarse, pedir el token, renovarlo y saber quién es el usuario.
/**
 * Login con JWT: /api/token/, /api/token/refresh/, /api/registro/ y /api/yo/.
 *
 * Responde igual que la API de Django con nuevo login: el login de React, Vue o React Native
 * generado con andamio funciona con las dos.
 */
import { Router } from 'express';
import { prisma } from '../db.js';
import { ErrorDeValidacion, validar } from '../errores.js';
import { aJson, Credenciales, Refresco, Registro } from './esquema.js';
import { claveDeCuenta, frenar, ipReal, LOGIN_POR_CUENTA, LOGIN_POR_IP, REGISTRO_POR_IP } from './limites.js';
import { crearToken, hashDe, puedeIngresar, requiereSesion, usuarioDelToken } from './seguridad.js';

export const @@pluralCamel@@Router = Router();

const CREDENCIALES_INCORRECTAS = 'No se encontró una cuenta de usuario activa para las credenciales dadas';
const DEMASIADAS_CUENTAS = 'Se crearon demasiadas cuentas desde tu conexión. Probá de nuevo más tarde.';
const DEMASIADOS_INTENTOS = 'Demasiados intentos de ingreso. Esperá unos minutos y probá de nuevo.';

/**
 * Reglas para una contraseña (las mismas ideas que Django).
 * @param {string} password
 * @param {string} username
 */
function problemasDeLaPassword(password, username) {
  // TODO(logica): más reglas si las necesitás (ej.: que tenga una mayúscula).
  const problemas = [];
  if (password.length < 8) problemas.push('La contraseña es demasiado corta. Debe contener al menos 8 caracteres.');
  if (/^\d+$/.test(password)) problemas.push('La contraseña está completamente en numérico.');
  if (username && password.toLowerCase().includes(username.toLowerCase())) {
    problemas.push('La contraseña es demasiado similar al nombre de usuario.');
  }
  return problemas;
}

@@pluralCamel@@Router.post('/registro/', async (req, res) => {
  // Cada pedido cuenta para el límite de su IP (limites): 10 por hora.
  const ip = ipReal(req);
  if (frenar(res, [[REGISTRO_POR_IP, ip]], DEMASIADAS_CUENTAS)) return;
  REGISTRO_POR_IP.anotar(ip);
  const { password, ...datos } = validar(Registro, req.body);
  /** @type {Record<string, string[]>} */
  const errores = {};
  if (await prisma.usuario.findUnique({ where: { username: datos.username } })) {
    errores.username = ['Ya existe un usuario con este nombre.'];
  }
  const problemas = problemasDeLaPassword(password, datos.username);
  if (problemas.length) errores.password = problemas;
  // El mismo formato que los demás errores: {"campo": ["mensaje"]}.
  if (Object.keys(errores).length) throw new ErrorDeValidacion(errores);
  const usuario = await prisma.usuario
    .create({ data: { ...datos, passwordHash: hashDe(password) } })
    .catch((error) => {
      // Dos registros con el mismo nombre al mismo tiempo: los dos pasaron la búsqueda de
      // arriba, pero la base (username es único) acepta solo el primero (P2002).
      if (error?.code === 'P2002') throw new ErrorDeValidacion({ username: ['Ya existe un usuario con este nombre.'] });
      throw error;
    });
  res.status(201).json(aJson(usuario));
});

// Con usuario y contraseña, devuelve el token de acceso y el de refresco.
@@pluralCamel@@Router.post('/token/', async (req, res) => {
  const { username, password } = validar(Credenciales, req.body);
  // Límite de intentos fallidos (limites): 5 por minuto desde una IP y 20 por hora a una cuenta.
  /** @type {import('./limites.js').Limites} */
  const limites = [
    [LOGIN_POR_IP, ipReal(req)],
    [LOGIN_POR_CUENTA, claveDeCuenta(username)],
  ];
  if (frenar(res, limites, DEMASIADOS_INTENTOS)) return;
  const usuario = await prisma.usuario.findUnique({ where: { username } });
  if (!puedeIngresar(usuario, password)) {
    for (const [limite, clave] of limites) limite.anotar(clave);
    res.status(401).json({ detail: CREDENCIALES_INCORRECTAS });
    return;
  }
  res.json({ access: await crearToken(usuario, 'access'), refresh: await crearToken(usuario, 'refresh') });
});

// Con el token de refresco, devuelve un token de acceso nuevo.
@@pluralCamel@@Router.post('/token/refresh/', async (req, res) => {
  const { refresh } = validar(Refresco, req.body);
  const usuario = await usuarioDelToken(refresh, 'refresh');
  if (!usuario) {
    res.status(401).json({ detail: 'El token no es válido o expiró.' });
    return;
  }
  res.json({ access: await crearToken(usuario, 'access') });
});

// El usuario dueño del token (sin token: 401).
@@pluralCamel@@Router.get('/yo/', requiereSesion, (req, res) => {
  res.json(aJson(res.locals.usuario));
});
