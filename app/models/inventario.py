
from datetime import datetime, timezone

from app.extensions import db


class Inventario(db.Model):

    __tablename__ = "inventario"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    producto_id = db.Column(
        db.BigInteger,
        db.ForeignKey("productos.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    cantidad = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    stock_minimo = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    stock_reservado_subasta = db.Column(
        db.Integer,
        nullable=False,
        default=0
    )

    fecha_actualizacion = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    producto = db.relationship(
        "Producto",
        back_populates="inventario"
    )

    @property
    def stock_disponible(self):
        return self.cantidad - self.stock_reservado_subasta

    def __repr__(self):
        return f"<Inventario producto={self.producto_id}>"
