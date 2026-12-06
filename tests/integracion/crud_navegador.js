// Prueba en el navegador del CRUD generado por andamio (React o Next.js) contra la API generada.
// Las direcciones pueden terminar con barra (Next.js full stack usa trailingSlash).
// La ejecuta tests/integracion/test_crud_navegador.py: node crud_navegador.js http://127.0.0.1:PUERTO
const { chromium } = require('playwright');
const ok = (c, m) => { if (!c) throw new Error('FALLÓ: ' + m); console.log('ok -', m); };
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  const errores = [];
  p.on('pageerror', (e) => errores.push(e.message));
  p.on('dialog', (d) => d.accept());
  const base = process.argv[2];
  await p.goto(base + '/productos');
  await p.getByText('Todavía no hay registros.').waitFor();
  ok(true, 'lista vacía');
  await p.getByRole('link', { name: 'Agregar' }).click();
  await p.waitForURL(/\/productos\/nuevo\/?$/);
  ok(true, 'botón Agregar lleva al formulario');
  const campos = { Nombre: 'Yerba mate', Descripcion: '1 kg', Precio: '4850.5', Stock: '24', Peso: '1', Vence: '2026-12-01', Publicado: '2026-11-19T10:30', Contacto: 'ventas@ejemplo.com' };
  for (const [etiqueta, valor] of Object.entries(campos)) await p.getByLabel(etiqueta).fill(valor);
  await p.getByLabel('Activo').check();
  await p.getByRole('button', { name: 'Guardar' }).click();
  await p.waitForURL(/\/productos\/\d+\/?$/);
  await p.getByText('Yerba mate').waitFor();
  // Django manda el decimal como texto ("4850.50"); FastAPI y Express, como número (4850.5).
  ok((await p.locator('dd').allInnerTexts()).some((texto) => ['4850.5', '4850.50'].includes(texto)), 'crear y ver el detalle (el precio, sin perder centavos)');
  ok((await p.locator('dd').allInnerTexts()).includes('Sí'), 'booleano mostrado como Sí');
  await p.getByRole('button', { name: 'Editar' }).click();
  await p.waitForURL(/\/editar\/?$/);
  await p.waitForFunction(() => document.querySelector('input')?.value === 'Yerba mate');
  ok(await p.getByLabel('Publicado').inputValue() === '2026-11-19T10:30', 'el formulario de edición trae los datos (fecha y hora incluida)');
  await p.getByLabel('Stock').fill('7');
  await p.getByRole('button', { name: 'Guardar' }).click();
  await p.waitForURL(/\/productos\/\d+\/?$/);
  await p.waitForFunction(() => [...document.querySelectorAll('dd')].some((d) => d.textContent === '7'));
  ok(true, 'editar (stock 24 → 7)');
  await p.goto(base + '/productos/nuevo');
  for (const [etiqueta, valor] of Object.entries(campos)) await p.getByLabel(etiqueta).fill(valor);
  await p.getByLabel('Precio').fill('123456789012');
  await p.getByRole('button', { name: 'Guardar' }).click();
  const error = p.locator('form small'); // el del campo (el pie de página también tiene un <small>)
  await error.first().waitFor();
  ok(/dígitos/.test(await error.first().innerText()), 'error de validación de la API debajo del campo: ' + await error.first().innerText());
  await p.getByRole('link', { name: 'Productos' }).click();
  await p.waitForURL(/\/productos\/?$/);
  ok(true, 'enlace del menú');
  await p.getByRole('link', { name: 'Yerba mate' }).click();
  await p.getByRole('button', { name: 'Eliminar' }).click();
  await p.waitForURL(/\/productos\/?$/);
  await p.getByText('Todavía no hay registros.').waitFor();
  ok(true, 'eliminar y volver a la lista');
  ok(errores.length === 0, 'sin errores de JavaScript ' + errores.join(' '));
  await b.close();
})().catch((e) => { console.error(e.message); process.exit(1); });
