"""Stack react-native: crear el proyecto y generar todas las piezas."""

import json

import pytest

from andamio.cli import main
from andamio.nucleo.plantillas import carpeta_incorporada

from .node import NPX, ejecutar, npm_install, requiere_node


def leer(ruta):
    return ruta.read_text(encoding="utf-8")


@pytest.fixture
def proyecto(en_carpeta, monkeypatch):
    assert main(["crear", "react-native", "Mi App"]) == 0
    raiz = en_carpeta / "mi-app"
    monkeypatch.chdir(raiz)
    return raiz


@pytest.fixture
def con_piezas(proyecto):
    assert main(["nuevo", "pantalla", "Detalle Producto", "--carpeta", "Productos"]) == 0
    assert main(["nuevo", "pantalla", "inicio", "--carpeta", "(Tabs)"]) == 0
    assert main(["nuevo", "componente", "Tarjeta"]) == 0
    assert main(["nuevo", "hook", "contador"]) == 0
    assert main(["nuevo", "servicio", "producto", "nombre:str", "precio:decimal", "stock:int"]) == 0
    assert main(["nuevo", "servicio", "cliente", "nombre", "email:email"]) == 0
    assert main(["nuevo", "pantalla", "productos", "--datos", "producto"]) == 0
    assert main(["nuevo", "pantalla", "cliente", "--carpeta", "clientes", "--datos", "cliente", "--uno"]) == 0
    assert main(["nuevo", "pantalla", "editar-producto", "--datos", "producto", "--form"]) == 0
    assert main(["nuevo", "servicio", "pedido", "numero:int", "cliente:fk"]) == 0
    assert main(["nuevo", "pantalla", "editar-pedido", "--datos", "pedido", "--form"]) == 0
    assert main(["nuevo", "pantalla", "pedido", "--datos", "pedido", "--uno"]) == 0
    assert main(["nuevo", "login"]) == 0
    assert main(["nuevo", "pantalla", "perfil", "--protegido"]) == 0
    assert main(["nuevo", "pantalla", "editar-cliente", "--datos", "cliente", "--form", "--protegido"]) == 0
    return proyecto


def test_relacion_en_el_formulario(con_piezas):
    pantalla = leer(con_piezas / "app/editar-pedido.tsx")
    for esperado in (
        "Pressable, ScrollView",
        "import { useConsulta } from '@/hooks/useConsulta';",
        "import { clienteService } from '@/services/clienteService';",
        "const { datos: clientes } = useConsulta(clienteService.listar);",
        "onPress={() => cambiar('cliente', opcion.id)}",
        "style={[styles.opcion, datos.cliente === opcion.id && styles.elegida]}",
        "  elegida: {",
    ):
        assert esperado in pantalla, esperado
    assert "{datos.cliente_texto ?? datos.cliente}" in leer(con_piezas / "app/pedido/[id].tsx")


def test_pantalla_con_formulario(con_piezas):
    pantalla = leer(con_piezas / "app/editar-producto.tsx")
    for esperado in (
        "import { Stack, router, useLocalSearchParams } from 'expo-router';",
        "import { useFormulario } from '@/hooks/useFormulario';",
        "const VACIO: ProductoDatos = {",
        "const { id } = useLocalSearchParams();",
        "if (guardado) router.back();",
        'keyboardType="number-pad"',
        "defaultValue={editando ? String(datos.stock) : ''}",
        "<Button title={editando ? 'Guardar cambios' : 'Agregar'}",
        "  entrada: {",
    ):
        assert esperado in pantalla, esperado
    assert (con_piezas / "hooks/useFormulario.ts").is_file()


def test_servicio_trae_el_hook_de_consulta(con_piezas):
    assert "export function useConsulta<T>" in leer(con_piezas / "hooks/useConsulta.ts")


def test_pantalla_sin_datos_queda_igual(proyecto):
    assert main(["nuevo", "pantalla", "acerca"]) == 0
    pantalla = leer(proyecto / "app/acerca.tsx")
    assert pantalla.startswith("import { Stack } from 'expo-router';\nimport { StyleSheet, Text, View } from 'react-native';\n\n//")
    assert "useConsulta" not in pantalla and "@@" not in pantalla
    assert not (proyecto / "hooks/useConsulta.ts").exists()


def test_pantalla_con_datos_lista(con_piezas):
    pantalla = leer(con_piezas / "app/productos.tsx")
    for esperado in (
        "import { ActivityIndicator, FlatList, StyleSheet, Text, View } from 'react-native';",
        "import { useConsulta } from '@/hooks/useConsulta';",
        "import { productoService } from '@/services/productoService';",
        "const { datos, cargando, error } = useConsulta(productoService.listar);",
        "renderItem={({ item }) => <Text style={styles.item}>{item.nombre}</Text>}",
        "  item: {",
    ):
        assert esperado in pantalla, esperado


def test_pantalla_con_datos_de_uno(con_piezas, capsys):
    pantalla = leer(con_piezas / "app/clientes/cliente/[id].tsx")
    for esperado in (
        "import { Stack, useLocalSearchParams } from 'expo-router';",
        "const id = Number(useLocalSearchParams().id);",
        "useConsulta(() => clienteService.obtener(id), [id]);",
        "<Text style={styles.etiqueta}>Email</Text>",
        "<Text>{datos.email}</Text>",
        "/** Pantalla en la ruta /clientes/cliente/[id] */",
    ):
        assert esperado in pantalla, esperado
    capsys.readouterr()
    assert main(["nuevo", "pantalla", "producto", "--datos", "producto", "--uno"]) == 0
    assert "router.push('/producto/1');" in capsys.readouterr().out


@pytest.mark.parametrize(
    "argumentos, mensaje",
    [
        (["pantalla", "pedidos", "--datos", "pedido"], "services/pedidoService.ts, que todavía no existe"),
        (["pantalla", "acerca", "--uno"], "--uno va junto con --datos"),
    ],
)
def test_pantalla_con_datos_errores(proyecto, capsys, argumentos, mensaje):
    capsys.readouterr()
    assert main(["nuevo", *argumentos]) == 1
    assert mensaje in capsys.readouterr().err


def test_estructura_del_proyecto(proyecto):
    for archivo in [
        "package.json", "app.json", "tsconfig.json", "expo-env.d.ts", "app/_layout.tsx", "app/index.tsx",
        "constants/app.ts", "components/index.ts", "assets/icon.png", ".env", ".env.example", ".gitignore",
    ]:  # fmt: skip
        assert (proyecto / archivo).is_file(), archivo
    paquete = json.loads(leer(proyecto / "package.json"))
    assert paquete["main"] == "expo-router/entry"
    dependencias = paquete["dependencies"]
    assert dependencias["expo"].startswith("~58.")
    assert dependencias["expo-router"].startswith("~58.")
    configuracion = json.loads(leer(proyecto / "app.json"))["expo"]
    assert configuracion["scheme"] == "mi-app"
    assert "expo-router" in configuracion["plugins"]
    assert json.loads(leer(proyecto / "tsconfig.json"))["compilerOptions"]["paths"] == {"@/*": ["./*"]}
    assert "EXPO_PUBLIC_API_URL=http://10.0.2.2:8000/api" in leer(proyecto / ".env")
    # El ícono (binario) se copia sin modificar.
    original = (carpeta_incorporada("react-native") / "ts" / "_proyecto" / "assets" / "icon.png").read_bytes()
    assert (proyecto / "assets/icon.png").read_bytes() == original


def test_jsx_sin_dobles_llaves(con_piezas):
    for archivo in list(con_piezas.rglob("*.tsx")) + list(con_piezas.rglob("*.ts")):
        assert "{{" not in leer(archivo), archivo


def test_pantallas(con_piezas):
    detalle = leer(con_piezas / "app/productos/detalle-producto.tsx")
    assert "export default function DetalleProductoPantalla()" in detalle
    assert "<Stack.Screen options={opciones} />" in detalle
    assert "const opciones = { title: 'Detalle producto' };" in detalle
    assert (con_piezas / "app/(tabs)/inicio.tsx").is_file()
    assert "/** Pantalla en la ruta /inicio */" in leer(con_piezas / "app/(tabs)/inicio.tsx")


def test_pantalla_sin_sufijo_duplicado_e_index(proyecto, capsys):
    assert main(["nuevo", "pantalla", "PerfilPantalla"]) == 0
    assert "export default function PerfilPantalla()" in leer(proyecto / "app/perfil.tsx")
    capsys.readouterr()
    assert main(["nuevo", "pantalla", "index", "--carpeta", "productos"]) == 0
    assert "router.push('/productos')" in capsys.readouterr().out


def test_pantalla_que_ya_existe(proyecto, capsys):
    assert main(["nuevo", "pantalla", "index"]) == 1
    assert "app/index.tsx" in capsys.readouterr().err.replace("\\", "/")


def test_carpeta_invalida(proyecto, capsys):
    assert main(["nuevo", "pantalla", "detalle", "--carpeta", "prod!"]) == 1
    assert "La carpeta" in capsys.readouterr().err


def test_componente_hook_y_servicio(con_piezas):
    assert "StyleSheet.create" in leer(con_piezas / "components/Tarjeta.tsx")
    assert "export { Tarjeta } from './Tarjeta';" in leer(con_piezas / "components/index.ts")
    assert "export function useContador<T>" in leer(con_piezas / "hooks/useContador.ts")
    http = leer(con_piezas / "services/http.ts")
    assert "process.env.EXPO_PUBLIC_API_URL" in http
    for texto in ("localhost", "10.0.2.2", "IP-DE-TU-PC", "0.0.0.0:8000"):
        assert texto in http
    assert "const RUTA = '/productos/';" in leer(con_piezas / "services/productoService.ts")


def test_detecta_react_native_antes_que_react(proyecto):
    from andamio.nucleo.deteccion import buscar_proyecto

    paquete = json.loads(leer(proyecto / "package.json"))
    paquete["dependencies"]["vite"] = "8.3.8"
    (proyecto / "package.json").write_text(json.dumps(paquete), encoding="utf-8")
    assert buscar_proyecto(proyecto / "app")[0].clave == "react-native"


def test_login(con_piezas):
    for archivo in (
        "services/authService.ts",
        "sesion/almacen.ts",
        "sesion/sesion.ts",
        "sesion/usePedirIngreso.tsx",
        "sesion/index.ts",
        "app/ingresar.tsx",
        "app/registro.tsx",
        "components/BotonSesion.tsx",
    ):
        assert (con_piezas / archivo).is_file(), archivo
    # El token se guarda cifrado en el celular (y la dependencia ya viene en el proyecto).
    assert "SecureStore.setItemAsync" in leer(con_piezas / "sesion/almacen.ts")
    assert "expo-secure-store" in json.loads(leer(con_piezas / "package.json"))["dependencies"]
    # Ingresar / Salir en la barra de arriba de todas las pantallas.
    layout = leer(con_piezas / "app/_layout.tsx")
    assert "import { BotonSesion } from '@/components/BotonSesion';" in layout
    assert "headerRight: () => <BotonSesion />," in layout
    assert "<Stack screenOptions={opciones} />" in layout
    # Los campos tienen nombre para los lectores de pantalla.
    assert 'accessibilityLabel="Contraseña"' in leer(con_piezas / "app/ingresar.tsx")
    assert "'/registro'" in leer(con_piezas / "app/ingresar.tsx")


def test_pantalla_protegida(con_piezas):
    perfil = leer(con_piezas / "app/perfil.tsx")
    assert "import { usePedirIngreso } from '@/sesion';" in perfil
    assert "if (pedirIngreso) {\n    return pedirIngreso;\n  }" in perfil
    # Los hooks de la pantalla van antes del return (reglas de los hooks).
    form = leer(con_piezas / "app/editar-cliente.tsx")
    pedir, estado, retorno = form.index("usePedirIngreso();"), form.index("useFormulario("), form.index("return pedirIngreso;")
    assert pedir < estado < retorno
    assert "usePedirIngreso" not in leer(con_piezas / "app/editar-producto.tsx")


def test_pantalla_protegida_sin_login(proyecto, capsys):
    assert main(["nuevo", "pantalla", "perfil", "--protegido"]) == 1
    assert "nuevo login" in capsys.readouterr().err
    assert not (proyecto / "app/perfil.tsx").exists()


def test_login_sin_registro_en_js(en_carpeta, monkeypatch):
    assert main(["crear", "react-native", "app", "--variante", "js"]) == 0
    monkeypatch.chdir(en_carpeta / "app")
    assert main(["nuevo", "login", "--sin-registro"]) == 0
    assert (en_carpeta / "app/app/ingresar.jsx").is_file()
    assert not (en_carpeta / "app/app/registro.jsx").exists()
    ingresar = leer(en_carpeta / "app/app/ingresar.jsx")
    assert "Link" not in ingresar and "Registrate" not in ingresar
    assert "headerRight: () => <BotonSesion />," in leer(en_carpeta / "app/app/_layout.jsx")


def test_login_con_http_viejo(proyecto, capsys):
    assert main(["nuevo", "servicio", "producto", "nombre:str"]) == 0
    http = proyecto / "services/http.ts"
    http.write_text(leer(http).replace("usarToken", "otraCosa"), encoding="utf-8")
    assert main(["nuevo", "login"]) == 1
    assert "no manda el token" in capsys.readouterr().err
    assert not (proyecto / "sesion").exists()


def test_login_en_un_proyecto_sin_marcadores_en_el_layout(proyecto, capsys):
    """Un proyecto de una versión anterior: el botón no se puede agregar solo; dice dónde pegarlo."""
    layout = proyecto / "app/_layout.tsx"
    layout.write_text("export default function Layout() {\n  return null;\n}\n", encoding="utf-8")
    assert main(["nuevo", "login"]) == 0
    salida = capsys.readouterr().out
    assert "headerRight: () => <BotonSesion />" in salida
    assert (proyecto / "sesion/sesion.ts").is_file()


def test_menu_pantalla_con_carpeta(proyecto, respuestas, capsys):
    respuestas(["1", "detalle", "n", "mal!", "(Tabs)", "", "s"])
    capsys.readouterr()
    assert main([]) == 0
    salida = capsys.readouterr().out
    assert "caracteres que no se pueden usar" in salida
    assert (proyecto / "app/(tabs)/detalle.tsx").is_file()


PANTALLA_QUE_USA_TODO = """\
import { useEffect, useState } from 'react';
import { Text, View } from 'react-native';

import { Tarjeta } from '@/components';
import { useContador } from '@/hooks/useContador';
import { clienteService } from '@/services/clienteService';
import { productoService, type Producto } from '@/services/productoService';

export default function PruebaUso() {
  const { valor, setValor } = useContador(0);
  const [productos, setProductos] = useState<Producto[]>([]);
  useEffect(() => {
    productoService.listar().then(setProductos).catch(() => setValor(-1));
    void clienteService.eliminar(1);
  }, [setValor]);
  return (
    <View>
      <Tarjeta>
        <Text>{valor}</Text>
        {productos.map((p) => (
          <Text key={p.id}>{Number(p.precio).toFixed(2)}</Text>
        ))}
      </Tarjeta>
    </View>
  );
}
"""


@pytest.mark.lento
@requiere_node
def test_npm_install_y_tsc(con_piezas):
    (con_piezas / "app/prueba-uso.tsx").write_text(PANTALLA_QUE_USA_TODO, encoding="utf-8")
    # Las plantillas exportadas (.andamio/) no son TypeScript válido: tsc tiene que ignorarlas.
    assert main(["plantillas", "exportar"]) == 0
    npm_install(con_piezas)
    ejecutar([NPX, "tsc", "--noEmit"], con_piezas)
    ejecutar([NPX, "expo", "install", "--check"], con_piezas, env={"EXPO_OFFLINE": "1"})
