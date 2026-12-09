// guía: Crear una cuenta (POST /api/registro/). Responde igual que la API de Django con nuevo login.
import { prisma } from '@/lib/db';
import { ErrorDeValidacion, leerJson, responder, validar } from '@/lib/errores';
import { frenar, ipReal, REGISTRO_POR_IP } from '@/lib/limites';
import { hashDe } from '@/lib/sesion';
import { aJson, Registro } from '@/lib/usuarios';

/**
 * Reglas para una contraseña (las mismas ideas que Django).
 * @param {string} password
 * @param {string} username
 * @returns {string[]}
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

/** @param {Request} request */
export async function POST(request) {
  return responder(async () => {
    // Cada pedido cuenta para el límite de su IP (lib/limites): 10 por hora.
    const ip = ipReal(request);
    const frenado = frenar([[REGISTRO_POR_IP, ip]], 'Se crearon demasiadas cuentas desde tu conexión. Probá de nuevo más tarde.');
    if (frenado) return frenado;
    REGISTRO_POR_IP.anotar(ip);
    const { password, ...datos } = validar(Registro, await leerJson(request));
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
    return Response.json(aJson(usuario), { status: 201 });
  });
}
