// guía: El puente: todo lo que las páginas piden a /api/... se reenvía a la API (lib/apiExterna).
// guía: /api/productos/3/ -> API_URL/productos/3/, con el token de la cookie si alguien ingresó.
import { pedirALaApi } from '@/lib/apiExterna';

/** @param {Request} request */
export async function GET(request) {
  return pedirALaApi(request);
}

/** @param {Request} request */
export async function POST(request) {
  return pedirALaApi(request);
}

/** @param {Request} request */
export async function PUT(request) {
  return pedirALaApi(request);
}

/** @param {Request} request */
export async function PATCH(request) {
  return pedirALaApi(request);
}

/** @param {Request} request */
export async function DELETE(request) {
  return pedirALaApi(request);
}
