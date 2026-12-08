// guía: El puente: todo lo que las páginas piden a /api/... se reenvía a la API (lib/apiExterna).
// guía: /api/productos/3/ -> API_URL/productos/3/, con el token de la cookie si alguien ingresó.
import { pedirALaApi } from '@/lib/apiExterna';

export async function GET(request: Request) {
  return pedirALaApi(request);
}

export async function POST(request: Request) {
  return pedirALaApi(request);
}

export async function PUT(request: Request) {
  return pedirALaApi(request);
}

export async function PATCH(request: Request) {
  return pedirALaApi(request);
}

export async function DELETE(request: Request) {
  return pedirALaApi(request);
}
