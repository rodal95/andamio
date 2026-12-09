// guía: Ingresar (POST /api/token/): con usuario y contraseña, el token de acceso y el de refresco.
import { prisma } from '@/lib/db';
import { leerJson, responder, validar } from '@/lib/errores';
import { claveDeCuenta, frenar, ipReal, LOGIN_POR_CUENTA, LOGIN_POR_IP } from '@/lib/limites';
import { puedeIngresar } from '@/lib/sesion';
import { cookieDeSesion, crearToken } from '@/lib/tokens';
import { Credenciales } from '@/lib/usuarios';

const CREDENCIALES_INCORRECTAS = 'No se encontró una cuenta de usuario activa para las credenciales dadas';
const DEMASIADOS_INTENTOS = 'Demasiados intentos de ingreso. Esperá unos minutos y probá de nuevo.';

/** @param {Request} request */
export async function POST(request) {
  return responder(async () => {
    const { username, password } = validar(Credenciales, await leerJson(request));
    // Límite de intentos fallidos (lib/limites): 5 por minuto desde una IP y 20 por hora a una cuenta.
    /** @type {import('@/lib/limites').Limites} */
    const limites = [
      [LOGIN_POR_IP, ipReal(request)],
      [LOGIN_POR_CUENTA, claveDeCuenta(username)],
    ];
    const frenado = frenar(limites, DEMASIADOS_INTENTOS);
    if (frenado) return frenado;
    const usuario = await prisma.usuario.findUnique({ where: { username } });
    if (!puedeIngresar(usuario, password)) {
      for (const [limite, clave] of limites) limite.anotar(clave);
      return Response.json({ detail: CREDENCIALES_INCORRECTAS }, { status: 401 });
    }
    const access = await crearToken(usuario.id, 'access');
    const refresh = await crearToken(usuario.id, 'refresh');
    // guía: Las otras apps (React, React Native...) usan los tokens de la respuesta; las páginas
    // guía: de este proyecto, la cookie, que el navegador guarda y manda sola.
    return Response.json({ access, refresh }, { headers: { 'Set-Cookie': cookieDeSesion(access, request) } });
  });
}
