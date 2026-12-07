
from datetime import datetime, timezone
from decimal import Decimal

from app.extensions import db


class Producto(db.Model):

    __tablename__ = "productos"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    vendedor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("vendedores.id", ondelete="RESTRICT"),
        nullable=False
    )

    categoria_id = db.Column(
        db.BigInteger,
        db.ForeignKey("categorias.id", ondelete="RESTRICT"),
        nullable=False
    )

    nombre = db.Column(
        db.String(150),
        nullable=False
    )

    descripcion = db.Column(
        db.Text
    )

    precio = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    imagen = db.Column(
        db.String(255)
    )

    estado = db.Column(
        db.String(20),
        nullable=False,
        default="borrador"
    )

    fecha_publicacion = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc)
    )

    vendedor = db.relationship(
        "Vendedor",
        back_populates="productos"
    )

    categoria = db.relationship(
        "Categoria",
        back_populates="productos"
    )

    inventario = db.relationship(
        "Inventario",
        back_populates="producto",
        uselist=False
    )

    @property
    def stock_disponible(self):
        if not self.inventario:
            return 0

        return (
            self.inventario.cantidad
            - self.inventario.stock_reservado_subasta
        )

    def __repr__(self):
        return f"<Producto {self.nombre}>"
