"""Casos de uso de emprendimientos: alta y edición, productos y requisitos presentados."""

import logging

from app.models import Emprendimiento, PresentacionRequisito, Producto, Usuario
from app.repositorios.emprendimientos import RepositorioEmprendimientos
from app.repositorios.requisitos import RepositorioRequisitos
from app.schemas.emprendimiento import EmprendimientoEntrada, PresentacionCrear, ProductoEntrada

logger = logging.getLogger(__name__)


class ServicioEmprendimientos:
    def __init__(
        self,
        emprendimientos: RepositorioEmprendimientos,
        requisitos: RepositorioRequisitos,
    ) -> None:
        self._emprendimientos = emprendimientos
        self._requisitos = requisitos

    # ---------- Emprendedor: sus emprendimientos ----------

    def crear(self, datos: EmprendimientoEntrada, duenio: Usuario) -> Emprendimiento:
        emprendimiento = Emprendimiento(**datos.model_dump(), usuario_id=duenio.id)
        creado = self._emprendimientos.agregar(emprendimiento)
        logger.info("Emprendimiento %s creado por usuario %s", creado.id, duenio.id)
        return creado

    def editar(
        self, emprendimiento_id: int, datos: EmprendimientoEntrada, usuario: Usuario
    ) -> Emprendimiento:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        emprendimiento.actualizar(**datos.model_dump())
        self._emprendimientos.guardar()
        return emprendimiento

    def listar_mios(self, duenio: Usuario) -> list[Emprendimiento]:
        return self._emprendimientos.listar_de_usuario(duenio.id)

    # ---------- Emprendedor: productos ----------

    def agregar_producto(
        self, emprendimiento_id: int, datos: ProductoEntrada, usuario: Usuario
    ) -> Producto:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        producto = emprendimiento.agregar_producto(**datos.model_dump())
        self._emprendimientos.guardar()
        return producto

    def editar_producto(
        self, emprendimiento_id: int, producto_id: int, datos: ProductoEntrada, usuario: Usuario
    ) -> Producto:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        producto = emprendimiento.obtener_producto(producto_id)
        producto.actualizar(**datos.model_dump())
        self._emprendimientos.guardar()
        return producto

    def quitar_producto(self, emprendimiento_id: int, producto_id: int, usuario: Usuario) -> None:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        emprendimiento.quitar_producto(producto_id)
        self._emprendimientos.guardar()

    # ---------- Emprendedor: requisitos ----------

    def presentar_requisito(
        self, emprendimiento_id: int, datos: PresentacionCrear, usuario: Usuario
    ) -> PresentacionRequisito:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        requisito = self._requisitos.obtener(datos.requisito_id)
        presentacion = emprendimiento.presentar_requisito(requisito, datos.comentario)
        self._emprendimientos.guardar()
        return presentacion

    def volver_a_presentar_requisito(
        self, emprendimiento_id: int, requisito_id: int, comentario: str | None, usuario: Usuario
    ) -> Emprendimiento:
        emprendimiento = self._obtener_propio(emprendimiento_id, usuario)
        emprendimiento.volver_a_presentar_requisito(requisito_id, comentario)
        self._emprendimientos.guardar()
        return emprendimiento

    # ---------- Lectura (dueño u organizador) ----------

    def obtener_visible(self, emprendimiento_id: int, usuario: Usuario) -> Emprendimiento:
        emprendimiento = self._emprendimientos.obtener(emprendimiento_id)
        if not usuario.es_organizador:
            emprendimiento.verificar_que_pertenece_a(usuario.id)
        return emprendimiento

    def listar_productos(self, emprendimiento_id: int) -> list[Producto]:
        return self._emprendimientos.obtener(emprendimiento_id).productos

    # ---------- Organizador: revisión de requisitos ----------

    def listar(self) -> list[Emprendimiento]:
        return self._emprendimientos.listar()

    def validar_requisito(self, emprendimiento_id: int, requisito_id: int) -> Emprendimiento:
        emprendimiento = self._emprendimientos.obtener(emprendimiento_id)
        emprendimiento.validar_requisito(requisito_id)
        self._emprendimientos.guardar()
        return emprendimiento

    def observar_requisito(
        self, emprendimiento_id: int, requisito_id: int, motivo: str
    ) -> Emprendimiento:
        emprendimiento = self._emprendimientos.obtener(emprendimiento_id)
        emprendimiento.observar_requisito(requisito_id, motivo)
        self._emprendimientos.guardar()
        return emprendimiento

    # ---------- Privados ----------

    def _obtener_propio(self, emprendimiento_id: int, usuario: Usuario) -> Emprendimiento:
        emprendimiento = self._emprendimientos.obtener(emprendimiento_id)
        emprendimiento.verificar_que_pertenece_a(usuario.id)
        return emprendimiento
