// Prueba en el navegador la lista del CRUD de Next.js: búsqueda (?search=, con espera entre
// teclas), páginas de a 20 (?page=), Atrás y los estados vacíos. Carga 25 productos en la API
// antes (con la API de Django llegan por páginas; con FastAPI y Express, enteros).
// La ejecuta tests/integracion/test_next.py: node crud_busqueda_navegador.js http://WEB http://API
const { chromium } = require('playwright');
const ok = (c, m) => { if (!c) throw new Error('FALLÓ: ' + m); console.log('ok -', m); };
(async () => {
  const [base, api] = process.argv.slice(2);
  for (let i = 1; i <= 25; i++) {
    const nombre = i <= 3 ? `Yerba ${i}` : `Mate ${i}`;
    const respuesta = await fetch(`${api}/productos/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ nombre, descripcion: '-', precio: '10.50', stock: i, peso: 1, activo: true, vence: '2026-12-01', publicado: '2026-11-19T10:30:00Z', contacto: 'a@b.com' }),
    });
    if (!respuesta.ok) throw new Error(`no se pudo cargar ${nombre}: ${respuesta.status} ${await respuesta.text()}`);
  }
  const b = await chromium.launch();
  const p = await b.newPage();
  const errores = [];
  p.on('pageerror', (e) => errores.push(e.message));
  const items = p.locator('ul li');

  await p.goto(base + '/productos');
  await p.getByText('Página 1 de 2 (25 en total)').waitFor();
  ok(await items.count() === 20, 'la lista muestra de a 20, con la cantidad de páginas');

  await p.getByRole('button', { name: 'Siguiente' }).click();
  await p.waitForURL(/\/productos\/?\?page=2$/);
  await p.getByText('Página 2 de 2').waitFor();
  ok(await items.count() === 5 && await p.getByRole('button', { name: 'Siguiente' }).isDisabled(), 'Siguiente: la página 2 queda en la dirección (?page=2)');

  await p.getByLabel(/Buscar/).fill('Yerba');
  await p.waitForURL(/\?search=Yerba$/);
  await p.getByRole('link', { name: 'Yerba 3' }).waitFor();
  ok(await items.count() === 3 && await p.getByRole('button', { name: 'Siguiente' }).count() === 0, 'buscar (con espera entre teclas) vuelve a la página 1 y filtra');

  await p.getByRole('link', { name: 'Yerba 2' }).click();
  await p.waitForURL(/\/productos\/\d+\/?$/);
  await p.goBack();
  await p.waitForURL(/\?search=Yerba$/);
  await p.getByRole('link', { name: 'Yerba 3' }).waitFor();
  ok(await p.getByLabel(/Buscar/).inputValue() === 'Yerba' && await items.count() === 3, 'al volver del detalle, la búsqueda sigue');

  await p.getByLabel(/Buscar/).fill('nada-que-ver');
  await p.getByText('No hay resultados para “nada-que-ver”.').waitFor();
  ok(true, 'sin resultados lo dice');

  ok(errores.length === 0, 'sin errores de JavaScript ' + errores.join(' '));
  await b.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
