// guía: Ingresar (POST /api/token/): le pide el token a la API y lo deja en una cookie httpOnly.
// guía: El token no vuelve a la página: el navegador guarda la cookie y la manda sola.
import { cookieDeSesion, pedirALaApi } from '@/lib/apiExterna';

export async function POST(request: Request) {
  const respuesta = await pedirALaApi(request, '/token/');
  if (!respuesta.ok) {
    return respuesta; // 400 o 401 (usuario o contraseña incorrectos): el error de la API, tal cual
  }
  const { access } = (await respuesta.json()) as { access: string };
  return new Response(null, { status: 204, headers: { 'Set-Cookie': cookieDeSesion(access, request) } });
}
