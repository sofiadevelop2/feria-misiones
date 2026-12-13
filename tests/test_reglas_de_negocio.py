"""Tests de las reglas de negocio. No necesitan base de datos ni servidor:
prueban el comportamiento de las entidades directamente."""

from datetime import date
from decimal import Decimal

import pytest

from app.dominio.errores import (
    ConflictoError,
    RecursoNoEncontradoError,
    ReglaDeNegocioVioladaError,
)
from app.models import Emprendimiento, EstadoParticipacion, Feria, Participacion, Requisito

MONOTRIBUTO = Requisito(id=1, nombre="Monotributo")
CARNET = Requisito(id=2, nombre="Carnet de manipulación")
CATALOGO = [MONOTRIBUTO, CARNET]

# ---------- Fábricas de objetos de prueba ----------


def crear_feria(cupo: int = 2) -> Feria:
    return Feria(
        id=1,
        nombre="Feria Costanera",
        lugar="Posadas",
        fecha=date(2026, 12, 20),
        cupo_puestos=cupo,
        organizador_id=1,
        participaciones=[],
    )


def crear_emprendimiento(id_: int, requisitos_validados: bool = True) -> Emprendimiento:
    emprendimiento = Emprendimiento(
        id=id_,
        nombre=f"Emprendimiento {id_}",
        rubro="Yerba",
        localidad="Oberá",
        usuario_id=id_,
        presentaciones=[],
        participaciones=[],
        productos=[],
    )
    if requisitos_validados:
        for requisito in CATALOGO:
            emprendimiento.presentar_requisito(requisito).validar()
    return emprendimiento


def postular_y_aprobar(feria: Feria, emprendimiento: Emprendimiento) -> Participacion:
    participacion = feria.recibir_postulacion(emprendimiento)
    feria.aprobar_postulacion(participacion, CATALOGO)
    return participacion


# ---------- Requisitos (RF-05) ----------


def test_no_se_presenta_dos_veces_el_mismo_requisito():
    emprendimiento = crear_emprendimiento(1, requisitos_validados=False)
    emprendimiento.presentar_requisito(MONOTRIBUTO)

    with pytest.raises(ConflictoError):
        emprendimiento.presentar_requisito(MONOTRIBUTO)


def test_observar_un_requisito_exige_motivo():
    emprendimiento = crear_emprendimiento(1, requisitos_validados=False)
    emprendimiento.presentar_requisito(MONOTRIBUTO)

    with pytest.raises(ReglaDeNegocioVioladaError, match="motivo"):
        emprendimiento.observar_requisito(MONOTRIBUTO.id, "   ")


def test_solo_se_vuelve_a_presentar_un_requisito_observado():
    emprendimiento = crear_emprendimiento(1, requisitos_validados=False)
    emprendimiento.presentar_requisito(MONOTRIBUTO)

    with pytest.raises(ReglaDeNegocioVioladaError, match="observado"):
        emprendimiento.volver_a_presentar_requisito(MONOTRIBUTO.id, "otra vez")


# ---------- Pertenencia: un recurso ajeno "no existe" (404, no 403) ----------


def test_un_emprendimiento_ajeno_se_trata_como_inexistente():
    emprendimiento = crear_emprendimiento(1)

    with pytest.raises(RecursoNoEncontradoError, match="no existe"):
        emprendimiento.verificar_que_pertenece_a(usuario_id=2)


def test_una_feria_de_otro_organizador_se_trata_como_inexistente():
    feria = crear_feria()

    with pytest.raises(RecursoNoEncontradoError, match="no existe"):
        feria.verificar_organizador(usuario_id=99)


# ---------- Productos (RF-02) ----------


def test_no_se_toca_un_producto_de_otro_emprendimiento():
    emprendimiento = crear_emprendimiento(1)
    emprendimiento.agregar_producto("Yerba 1kg", None, Decimal("4500"))

    with pytest.raises(RecursoNoEncontradoError):
        emprendimiento.quitar_producto(producto_id=999)


# ---------- Postulación (RF-06) ----------


def test_postulacion_nueva_queda_pendiente_aunque_falten_requisitos():
    feria = crear_feria()
    sin_requisitos = crear_emprendimiento(1, requisitos_validados=False)

    participacion = feria.recibir_postulacion(sin_requisitos)

    assert participacion.estado == EstadoParticipacion.PENDIENTE


def test_feria_cerrada_no_recibe_postulaciones():
    feria = crear_feria()
    feria.cerrar()

    with pytest.raises(ReglaDeNegocioVioladaError, match="no está abierta"):
        feria.recibir_postulacion(crear_emprendimiento(1))


def test_no_se_postula_dos_veces_a_la_misma_feria():
    feria = crear_feria()
    emprendimiento = crear_emprendimiento(1)
    feria.recibir_postulacion(emprendimiento)

    with pytest.raises(ConflictoError):
        feria.recibir_postulacion(emprendimiento)


# ---------- Aprobación (RF-07) ----------


def test_no_se_aprueba_una_postulacion_con_requisitos_sin_validar():
    feria = crear_feria()
    emprendimiento = crear_emprendimiento(1, requisitos_validados=False)
    emprendimiento.presentar_requisito(MONOTRIBUTO).validar()
    participacion = feria.recibir_postulacion(emprendimiento)

    with pytest.raises(ReglaDeNegocioVioladaError, match="Carnet de manipulación"):
        feria.aprobar_postulacion(participacion, CATALOGO)

    assert participacion.estado == EstadoParticipacion.PENDIENTE


def test_se_aprueba_una_postulacion_con_todos_los_requisitos_validados():
    feria = crear_feria()

    participacion = postular_y_aprobar(feria, crear_emprendimiento(1))

    assert participacion.estado == EstadoParticipacion.APROBADA


def test_una_postulacion_rechazada_no_se_puede_aprobar():
    feria = crear_feria()
    participacion = feria.recibir_postulacion(crear_emprendimiento(1))
    feria.rechazar_postulacion(participacion)

    with pytest.raises(ReglaDeNegocioVioladaError, match="no puede pasar"):
        feria.aprobar_postulacion(participacion, CATALOGO)


# ---------- Cupo y lista de espera (RF-08 y RF-09) ----------


def test_con_cupo_lleno_la_postulacion_va_a_lista_de_espera():
    feria = crear_feria(cupo=1)
    postular_y_aprobar(feria, crear_emprendimiento(1))

    segunda = postular_y_aprobar(feria, crear_emprendimiento(2))

    assert segunda.estado == EstadoParticipacion.EN_ESPERA
    assert feria.puestos_ocupados == 1


def test_al_darse_de_baja_sube_el_primero_de_la_lista_de_espera():
    feria = crear_feria(cupo=1)
    primera = postular_y_aprobar(feria, crear_emprendimiento(1))
    segunda = postular_y_aprobar(feria, crear_emprendimiento(2))
    tercera = postular_y_aprobar(feria, crear_emprendimiento(3))

    promovida = feria.dar_de_baja(primera)

    assert promovida is segunda
    assert segunda.estado == EstadoParticipacion.APROBADA
    assert tercera.estado == EstadoParticipacion.EN_ESPERA
    assert feria.puestos_ocupados == 1


def test_baja_de_una_postulacion_en_espera_no_promueve_a_nadie():
    feria = crear_feria(cupo=1)
    postular_y_aprobar(feria, crear_emprendimiento(1))
    en_espera = postular_y_aprobar(feria, crear_emprendimiento(2))

    assert feria.dar_de_baja(en_espera) is None


# ---------- Edición y cancelación de ferias (RF-03) ----------


def test_agrandar_el_cupo_hace_subir_a_los_que_estaban_en_espera():
    feria = crear_feria(cupo=1)
    postular_y_aprobar(feria, crear_emprendimiento(1))
    en_espera = postular_y_aprobar(feria, crear_emprendimiento(2))

    promovidas = feria.actualizar("Feria Costanera", "Posadas", date(2026, 12, 20), 2)

    assert promovidas == [en_espera]
    assert en_espera.estado == EstadoParticipacion.APROBADA


def test_el_cupo_no_puede_quedar_menor_a_los_puestos_aprobados():
    feria = crear_feria(cupo=2)
    postular_y_aprobar(feria, crear_emprendimiento(1))
    postular_y_aprobar(feria, crear_emprendimiento(2))

    with pytest.raises(ReglaDeNegocioVioladaError, match="puestos ya aprobados"):
        feria.actualizar("Feria Costanera", "Posadas", date(2026, 12, 20), 1)


def test_feria_cancelada_no_aprueba_postulaciones():
    feria = crear_feria()
    participacion = feria.recibir_postulacion(crear_emprendimiento(1))
    feria.cancelar()

    with pytest.raises(ReglaDeNegocioVioladaError, match="cancelada"):
        feria.aprobar_postulacion(participacion, CATALOGO)


def test_solo_se_cierra_una_feria_abierta():
    feria = crear_feria()
    feria.cancelar()

    with pytest.raises(ReglaDeNegocioVioladaError, match="abierta"):
        feria.cerrar()
