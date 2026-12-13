"""Verificación de punta a punta del flujo de negocio contra la API levantada.

Uso (con `docker compose up -d --build` corriendo):
    python scripts/verificar_flujo.py
    python scripts/verificar_flujo.py http://otra-direccion:8000

Usa solo la biblioteca estándar. Crea usuarios con emails únicos en cada corrida.
Por el rate limiting (5 pedidos por minuto en login y registro), esperá un minuto
entre una corrida y la siguiente.
"""

import json
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

URL_POR_DEFECTO = "http://localhost:8000"
ORGANIZADOR = ("organizador@feriamisiones.com", "organizador123")
CUPO_AMPLIADO = 2
# (token del dueño, id de su emprendimiento)
type Emprendedor = tuple[str, int]
DATOS_FERIA = {
    "nombre": "Feria Costanera",
    "lugar": "Posadas",
    "fecha": "2026-12-20",
    "cupo_puestos": 1,
}
PASSWORD_PRUEBA = "clave-segura"

Condicion = Callable[[Any], bool]


@dataclass
class Respuesta:
    codigo: int
    cuerpo: Any


@dataclass
class ClienteAPI:
    url_base: str

    def pedir(
        self,
        metodo: str,
        ruta: str,
        token: str | None = None,
        cuerpo_json: dict | None = None,
        formulario: dict | None = None,
    ) -> Respuesta:
        encabezados = {"Authorization": f"Bearer {token}"} if token else {}
        datos = None
        if cuerpo_json is not None:
            datos = json.dumps(cuerpo_json).encode()
            encabezados["Content-Type"] = "application/json"
        elif formulario is not None:
            datos = urllib.parse.urlencode(formulario).encode()
            encabezados["Content-Type"] = "application/x-www-form-urlencoded"
        pedido = urllib.request.Request(
            self.url_base + ruta, data=datos, headers=encabezados, method=metodo
        )
        try:
            with urllib.request.urlopen(pedido) as respuesta:  # noqa: S310 (URL controlada)
                return Respuesta(respuesta.status, _leer_json(respuesta.read()))
        except urllib.error.HTTPError as error:
            return Respuesta(error.code, _leer_json(error.read()))

    def iniciar_sesion(self, email: str, password: str) -> str:
        respuesta = self.pedir(
            "POST", "/auth/login", formulario={"username": email, "password": password}
        )
        if respuesta.codigo != 200:  # noqa: PLR2004
            sys.exit(f"No se pudo iniciar sesión con {email}: {respuesta.cuerpo}")
        return respuesta.cuerpo["access_token"]

    def registrar_emprendedor(self, nombre: str) -> str:
        email = f"{nombre}-{uuid.uuid4().hex[:6]}@prueba.com"
        datos = {"nombre": nombre, "email": email, "password": PASSWORD_PRUEBA}
        self.pedir("POST", "/auth/registro", cuerpo_json=datos)
        return self.iniciar_sesion(email, PASSWORD_PRUEBA)


def _leer_json(contenido: bytes) -> Any:
    return json.loads(contenido) if contenido else None


@dataclass
class Verificador:
    fallas: list[str] = field(default_factory=list)
    total: int = 0

    def chequear(
        self,
        descripcion: str,
        respuesta: Respuesta,
        codigo_esperado: int,
        condicion: Condicion = lambda _: True,
    ) -> Any:
        self.total += 1
        paso = respuesta.codigo == codigo_esperado and condicion(respuesta.cuerpo)
        if not paso:
            self.fallas.append(f"{descripcion}: {respuesta.codigo} {respuesta.cuerpo}")
        print(f"{'[OK]   ' if paso else '[FALLO]'} {descripcion}  [{respuesta.codigo}]")
        return respuesta.cuerpo

    def requerir(
        self,
        descripcion: str,
        respuesta: Respuesta,
        codigo_esperado: int,
        condicion: Condicion = lambda _: True,
    ) -> Any:
        """Como chequear, pero si falla corta: los pasos siguientes dependen de este."""
        cuerpo = self.chequear(descripcion, respuesta, codigo_esperado, condicion)
        if self.fallas and self.fallas[-1].startswith(descripcion):
            sys.exit(f"\nNo se puede seguir: falló '{descripcion}'.\nDetalle: {respuesta.cuerpo}")
        return cuerpo

    def titulo(self, texto: str) -> None:
        print(f"\n── {texto} ──")


# ---------------------------------------------------------------------------
# Escenarios
# ---------------------------------------------------------------------------


def preparar_requisitos(api: ClienteAPI, v: Verificador, org: str) -> list[int]:
    """Gestiona el catálogo (RF-04) y devuelve los ids de TODOS los requisitos que existen."""
    v.titulo("Catálogo de requisitos (RF-04)")
    sufijo = uuid.uuid4().hex[:4]
    creados = [
        v.requerir(
            f"Organizador crea requisito '{nombre}'",
            api.pedir("POST", "/requisitos", org, {"nombre": nombre}),
            201,
        )["id"]
        for nombre in (f"Monotributo {sufijo}", f"Carnet {sufijo}", f"Borrar {sufijo}")
    ]
    v.chequear(
        "Lo edita",
        api.pedir(
            "PUT",
            f"/requisitos/{creados[1]}",
            org,
            {"nombre": f"Carnet de manipulación {sufijo}", "descripcion": "Vigente"},
        ),
        200,
        lambda r: r["descripcion"] == "Vigente",
    )
    v.chequear(
        "Borra uno que nadie presentó",
        api.pedir("DELETE", f"/requisitos/{creados[2]}", org),
        204,
    )
    return [r["id"] for r in api.pedir("GET", "/requisitos", org).cuerpo]


def registrar_emprendimiento(api: ClienteAPI, v: Verificador, dueno: str) -> int:
    v.titulo("Emprendimiento y productos (RF-02)")
    datos = {"nombre": "Yerba Ana", "rubro": "Yerba", "localidad": "Oberá"}
    eid = v.requerir(
        "Emprendedora registra su emprendimiento",
        api.pedir("POST", "/emprendimientos", dueno, datos),
        201,
    )["id"]
    base = f"/emprendimientos/{eid}"
    v.chequear(
        "Lo edita",
        api.pedir("PUT", base, dueno, datos | {"descripcion": "Yerba agroecológica"}),
        200,
        lambda e: e["descripcion"] == "Yerba agroecológica",
    )
    producto = {"nombre": "Yerba 1kg", "descripcion": "Barbacuá", "precio": "3500"}
    pid = v.requerir(
        "Agrega un producto",
        api.pedir("POST", f"{base}/productos", dueno, producto),
        201,
    )["id"]
    v.chequear(
        "Edita el producto",
        api.pedir("PUT", f"{base}/productos/{pid}", dueno, producto | {"precio": "3800"}),
        200,
        lambda p: p["precio"] == "3800.00",
    )
    api.pedir("POST", f"{base}/productos", dueno, {"nombre": "Para borrar", "precio": "1"})
    ultimo = api.pedir("GET", f"{base}/productos", dueno).cuerpo[-1]["id"]
    v.chequear(
        "Quita un producto",
        api.pedir("DELETE", f"{base}/productos/{ultimo}", dueno),
        204,
    )
    return eid


def presentar_y_validar_requisitos(
    api: ClienteAPI, v: Verificador, org: str, emprendedor: Emprendedor, requisitos: list[int]
) -> None:
    v.titulo("Presentar, observar y validar requisitos (RF-05)")
    dueno, eid = emprendedor
    base = f"/emprendimientos/{eid}"
    observado = requisitos[-1]
    for requisito_id in requisitos:
        v.chequear(
            f"Presenta el requisito {requisito_id}",
            api.pedir("POST", f"{base}/requisitos", dueno, {"requisito_id": requisito_id}),
            201,
        )
    v.chequear(
        "Organizador observa un requisito",
        api.pedir("POST", f"{base}/requisitos/{observado}/observar", org, {"motivo": "Vencido"}),
        200,
    )
    v.chequear(
        "Emprendedora lo vuelve a presentar",
        api.pedir("PUT", f"{base}/requisitos/{observado}", dueno, {"requisito_id": observado}),
        200,
    )
    for requisito_id in requisitos:
        v.chequear(
            f"Organizador valida el requisito {requisito_id}",
            api.pedir("POST", f"{base}/requisitos/{requisito_id}/validar", org),
            200,
        )


def emprendimiento_listo(
    api: ClienteAPI, org: str, dueno: str, nombre: str, requisitos: list[int]
) -> int:
    """Registra un emprendimiento con todo validado, sin verificar cada paso (ya se probó)."""
    datos = {"nombre": nombre, "rubro": "Chipá", "localidad": "Posadas"}
    eid = api.pedir("POST", "/emprendimientos", dueno, datos).cuerpo["id"]
    base = f"/emprendimientos/{eid}"
    for requisito_id in requisitos:
        api.pedir("POST", f"{base}/requisitos", dueno, {"requisito_id": requisito_id})
        api.pedir("POST", f"{base}/requisitos/{requisito_id}/validar", org)
    return eid


def verificar_permisos(api: ClienteAPI, v: Verificador, org: str, ajeno: str, eid: int) -> None:
    v.titulo("Permisos y pertenencia")
    v.chequear(
        "Otro emprendedor no puede ver un emprendimiento ajeno → 404 (para él no existe)",
        api.pedir("GET", f"/emprendimientos/{eid}", ajeno),
        404,
    )
    v.chequear(
        "Ni editarlo → 404",
        api.pedir(
            "PUT",
            f"/emprendimientos/{eid}",
            ajeno,
            {"nombre": "Robado", "rubro": "Yerba", "localidad": "Posadas"},
        ),
        404,
    )
    v.chequear(
        "Un emprendedor no puede crear ferias (rol equivocado) → 403",
        api.pedir("POST", "/ferias", ajeno, DATOS_FERIA),
        403,
    )
    v.chequear(
        "Un organizador no puede crear emprendimientos (rol equivocado) → 403",
        api.pedir("POST", "/emprendimientos", org, {"nombre": "X", "rubro": "Y"}),
        403,
    )
    v.chequear("Sin token → 401", api.pedir("GET", "/auth/yo"), 401)


def verificar_aprobacion_exige_requisitos(
    api: ClienteAPI, v: Verificador, org: str, ana: str, eid_ana: int
) -> tuple[str, int]:
    """Devuelve la ruta de la feria creada y el id de la postulación de Ana."""
    v.titulo("Postular y aprobar exige requisitos validados (RF-06 y RF-07)")
    feria = v.requerir(
        "Organizador crea una feria con 1 puesto (RF-03)",
        api.pedir("POST", "/ferias", org, DATOS_FERIA),
        201,
    )
    ruta_postulaciones = f"/ferias/{feria['id']}/postulaciones"
    pendiente = v.requerir(
        "Ana se postula aunque todavía no tenga los requisitos → pendiente",
        api.pedir("POST", ruta_postulaciones, ana, {"emprendimiento_id": eid_ana}),
        201,
        lambda p: p["estado"] == "pendiente",
    )["id"]
    v.chequear(
        "No puede postularse dos veces a la misma feria (duplicado) → 409",
        api.pedir("POST", ruta_postulaciones, ana, {"emprendimiento_id": eid_ana}),
        409,
    )
    v.chequear(
        "Aprobar sin los requisitos validados (regla de negocio) → 400",
        api.pedir("POST", f"/postulaciones/{pendiente}/aprobar", org),
        400,
    )
    return f"/ferias/{feria['id']}", pendiente


def verificar_cupo_y_espera(
    api: ClienteAPI,
    v: Verificador,
    feria: tuple[str, int],
    org: str,
    postulantes: list[Emprendedor],
) -> None:
    v.titulo("Cupo, lista de espera, baja y edición de la feria (RF-03, RF-08 a RF-10)")
    ruta_feria, primera = feria
    ruta_postulaciones = f"{ruta_feria}/postulaciones"
    (ana, eid_ana), *otros = postulantes
    postulaciones = [primera] + [
        v.requerir(
            f"Emprendimiento {eid} se postula",
            api.pedir("POST", ruta_postulaciones, token, {"emprendimiento_id": eid}),
            201,
        )["id"]
        for token, eid in otros
    ]
    _, segunda, tercera = postulaciones
    for postulacion_id, estado in zip(
        postulaciones, ("aprobada", "en_espera", "en_espera"), strict=True
    ):
        v.chequear(
            f"Aprobar postulación {postulacion_id} → {estado}",
            api.pedir("POST", f"/postulaciones/{postulacion_id}/aprobar", org),
            200,
            lambda p, estado=estado: p["estado"] == estado,
        )
    v.chequear(
        "El organizador filtra las postulaciones en espera (RF-10)",
        api.pedir("GET", f"{ruta_postulaciones}?estado=en_espera", org),
        200,
        lambda ps: [p["id"] for p in ps] == [segunda, tercera],
    )
    v.chequear(
        "Ana ve el estado de sus postulaciones (RF-10)",
        api.pedir("GET", f"/emprendimientos/{eid_ana}/postulaciones", ana),
        200,
        lambda ps: ps[0]["estado"] == "aprobada",
    )
    v.chequear(
        "Ana se da de baja → sube la primera de la lista de espera (RF-09)",
        api.pedir("POST", f"/postulaciones/{primera}/baja", ana),
        200,
        lambda r: r["promovida_desde_lista_de_espera"]["id"] == segunda,
    )
    v.chequear(
        "El organizador agranda el cupo a 2 → sube la que seguía en espera",
        api.pedir("PUT", ruta_feria, org, DATOS_FERIA | {"cupo_puestos": CUPO_AMPLIADO}),
        200,
        lambda f: f["puestos_ocupados"] == CUPO_AMPLIADO,
    )
    v.chequear(
        "Cierra la inscripción",
        api.pedir("POST", f"{ruta_feria}/cerrar", org),
        200,
        lambda f: f["estado"] == "cerrada",
    )
    v.chequear(
        "La cancela",
        api.pedir("POST", f"{ruta_feria}/cancelar", org),
        200,
        lambda f: f["estado"] == "cancelada",
    )


def main() -> None:
    api = ClienteAPI(sys.argv[1] if len(sys.argv) > 1 else URL_POR_DEFECTO)
    v = Verificador()

    salud = api.pedir("GET", "/salud")
    if salud.codigo != 200:  # noqa: PLR2004
        sys.exit(f"La API no responde en {api.url_base}. ¿Corriste docker compose up?")

    org = api.iniciar_sesion(*ORGANIZADOR)
    ana, beto, caro = (api.registrar_emprendedor(n) for n in ("Ana", "Beto", "Caro"))

    requisitos = preparar_requisitos(api, v, org)
    eid_ana = registrar_emprendimiento(api, v, ana)
    verificar_permisos(api, v, org, beto, eid_ana)
    feria = verificar_aprobacion_exige_requisitos(api, v, org, ana, eid_ana)
    presentar_y_validar_requisitos(api, v, org, (ana, eid_ana), requisitos)
    postulantes = [
        (ana, eid_ana),
        (beto, emprendimiento_listo(api, org, beto, "Chipá Beto", requisitos)),
        (caro, emprendimiento_listo(api, org, caro, "Dulces Caro", requisitos)),
    ]
    verificar_cupo_y_espera(api, v, feria, org, postulantes)

    print(f"\nResultado: {v.total - len(v.fallas)}/{v.total} verificaciones correctas")
    if v.fallas:
        print("\nFallaron:")
        for falla in v.fallas:
            print(f"  - {falla}")
        sys.exit(1)


if __name__ == "__main__":
    main()
