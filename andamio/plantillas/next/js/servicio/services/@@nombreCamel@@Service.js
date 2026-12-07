import { http } from './http';
import { pedirPagina } from './paginas';

/**
 * @@nombreTitulo@@ tal como lo devuelve la API: /api/@@plural@@/
 * (Estos comentarios le dicen al editor qué campos tiene, para que los autocomplete.)
 *
 * @typedef {Object} @@Nombre@@
 * @property {number} id
 @@campos_jsdoc@@
 * @property {string} creado
 * @property {string} actualizado
 */

/**
 * Datos para crear o modificar: todo menos lo que completa el servidor.
 * @typedef {Omit<@@Nombre@@, 'id' | 'creado' | 'actualizado'>} @@Nombre@@Datos
 */

// Con barra al final: así son las rutas de las APIs que genera andamio.
const RUTA = '/@@plural@@/';

export const @@nombreCamel@@Service = {
  /** @returns {Promise<@@Nombre@@[]>} La API de Django la manda por páginas ({ count, results }, de a 20); FastAPI y Express, entera. */
  listar: () => http.get(RUTA).then((datos) => (Array.isArray(datos) ? datos : datos.results)),
  /** Una página de la lista (de a 20), con búsqueda en los campos de texto: la usa la lista del crud. @returns {Promise<import('./paginas').Pagina<@@Nombre@@>>} */
  buscar: (busqueda = '', pagina = 1) => pedirPagina(RUTA, busqueda, pagina),
  /** @param {number} id @returns {Promise<@@Nombre@@>} */
  obtener: (id) => http.get(`${RUTA}${id}/`),
  /** @param {@@Nombre@@Datos} datos @returns {Promise<@@Nombre@@>} */
  crear: (datos) => http.post(RUTA, datos),
  /**
   * Modifica solo los campos que mandes.
   * @param {number} id
   * @param {Partial<@@Nombre@@Datos>} datos
   * @returns {Promise<@@Nombre@@>}
   */
  actualizar: (id, datos) => http.patch(`${RUTA}${id}/`, datos),
  /** @param {number} id */
  eliminar: (id) => http.delete(`${RUTA}${id}/`),
};
