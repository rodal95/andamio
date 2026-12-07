'use client';

import Link from 'next/link';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';
import { Suspense, useEffect, useRef, useState } from 'react';
import { useConsulta } from '@/hooks/useConsulta';
import { @@nombreCamel@@Service } from '@/services/@@nombreCamel@@Service';
import styles from './@@pluralKebab@@.module.css';

/**
 * Lista de @@titulo@@ (ruta /@@pluralKebab@@): pide una página a la API con buscar(), de a 20.
 * La búsqueda y la página quedan en la dirección (/@@pluralKebab@@?search=texto&page=2): al
 * volver del detalle, o con Atrás, la lista está como la dejaste.
 * 'use client': la página se ejecuta en el navegador, porque usa estado y pide los datos desde ahí.
 */
export default function @@Plural@@Page() {
  // guía: useSearchParams (leer ?search= y ?page=) necesita un Suspense alrededor.
  return (
    <Suspense fallback={<p>Cargando…</p>}>
      <Lista />
    </Suspense>
  );
}

function Lista() {
  const router = useRouter();
  const ruta = usePathname();
  const parametros = useSearchParams();
  const busqueda = parametros.get('search') ?? '';
  const pagina = Math.max(1, Math.floor(Number(parametros.get('page'))) || 1);
  const { datos: recibidos, cargando, error } = useConsulta(() => @@nombreCamel@@Service.buscar(busqueda, pagina), [busqueda, pagina]);
  // guía: Mientras llega otra página o búsqueda, no se muestra la anterior (diría "Página 2" con los de la 1).
  const datos = cargando ? null : recibidos;

  // guía: Lo que se escribe en el buscador; la búsqueda (?search=) cambia 300 ms después de la
  // guía: última tecla, para no pedirle a la API una vez por letra.
  const [texto, setTexto] = useState(busqueda);
  const enviada = useRef(busqueda);

  /**
   * Cambia la dirección: la lista se vuelve a pedir sola.
   * @param {string} nuevaBusqueda
   * @param {number} nuevaPagina
   * @param {boolean} [reemplazar] true: sin sumar un paso al historial (Atrás)
   */
  function irA(nuevaBusqueda, nuevaPagina, reemplazar = false) {
    const nuevos = new URLSearchParams();
    if (nuevaBusqueda) nuevos.set('search', nuevaBusqueda);
    if (nuevaPagina > 1) nuevos.set('page', String(nuevaPagina));
    const consulta = nuevos.toString();
    const destino = consulta ? `${ruta}?${consulta}` : ruta;
    if (reemplazar) router.replace(destino);
    else router.push(destino);
  }

  // Si la dirección cambia por otro lado (Atrás, un enlace), el buscador la acompaña.
  useEffect(() => {
    if (busqueda !== enviada.current) {
      enviada.current = busqueda;
      setTexto(busqueda);
    }
  }, [busqueda]);

  useEffect(() => {
    const limpio = texto.trim();
    if (limpio === busqueda) return;
    const espera = setTimeout(() => {
      enviada.current = limpio;
      irA(limpio, 1, true); // una búsqueda nueva empieza en la página 1
    }, 300);
    return () => clearTimeout(espera);
  }, [texto, busqueda]);

  return (
    <section>
      <div className={styles.encabezado}>
        <h1>@@titulo@@</h1>
        <Link href="/@@pluralKebab@@/nuevo">Agregar</Link>
      </div>
      <input
        type="search"
        className={styles.buscar}
        placeholder="Buscar…"
        aria-label="Buscar @@titulo@@"
        value={texto}
        onChange={(e) => setTexto(e.target.value)}
      />
      {cargando && <p>Cargando…</p>}
      {error && (
        <p className={styles.error}>
          No se pudo cargar la lista: {error} {pagina > 1 && <Link href={ruta}>Ir a la primera página</Link>}
        </p>
      )}
      {datos?.total === 0 &&
        (busqueda ? (
          <p className={styles.vacio}>No hay resultados para “{busqueda}”.</p>
        ) : (
          <div className={styles.vacio}>
            <p>Todavía no hay registros.</p>
            <Link href="/@@pluralKebab@@/nuevo">Crear el primero</Link>
          </div>
        ))}
      <ul className={styles.lista}>
        {datos?.resultados.map((item) => (
          <li key={item.id}>
            <Link href={`/@@pluralKebab@@/${item.id}`}>{@@texto_item@@}</Link>
          </li>
        ))}
      </ul>
      {datos && datos.paginas > 1 && (
        <nav className={styles.paginas} aria-label="Páginas">
          <button type="button" disabled={pagina <= 1} onClick={() => irA(busqueda, pagina - 1)}>
            Anterior
          </button>
          <span>
            Página {pagina} de {datos.paginas} ({datos.total} en total)
          </span>
          <button type="button" disabled={pagina >= datos.paginas} onClick={() => irA(busqueda, pagina + 1)}>
            Siguiente
          </button>
        </nav>
      )}
    </section>
  );
}
