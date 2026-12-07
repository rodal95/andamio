import { http } from './http';
import { pedirPagina } from './paginas';

/** @@nombreTitulo@@ tal como lo devuelve la API: /api/@@plural@@/ */
export interface @@Nombre@@ {
  id: number;
  @@campos_ts@@
  creado: string;
  actualizado: string;
}

/** Datos para crear o modificar: todo menos lo que completa el servidor. */
export type @@Nombre@@Datos = Omit<@@Nombre@@, 'id' | 'creado' | 'actualizado'>;

// Con barra al final: así son las rutas de las APIs que genera andamio.
const RUTA = '/@@plural@@/';

export const @@nombreCamel@@Service = {
  // La API de Django manda la lista por páginas ({ count, results }, de a 20); FastAPI y Express, entera.
  listar: () => http.get<@@Nombre@@[] | { results: @@Nombre@@[] }>(RUTA).then((datos) => (Array.isArray(datos) ? datos : datos.results)),
  /** Una página de la lista (de a 20), con búsqueda en los campos de texto: la usa la lista del crud. */
  buscar: (busqueda = '', pagina = 1) => pedirPagina<@@Nombre@@>(RUTA, busqueda, pagina),
  obtener: (id: number) => http.get<@@Nombre@@>(`${RUTA}${id}/`),
  crear: (datos: @@Nombre@@Datos) => http.post<@@Nombre@@>(RUTA, datos),
  /** Modifica solo los campos que mandes. */
  actualizar: (id: number, datos: Partial<@@Nombre@@Datos>) => http.patch<@@Nombre@@>(`${RUTA}${id}/`, datos),
  eliminar: (id: number) => http.delete(`${RUTA}${id}/`),
};
