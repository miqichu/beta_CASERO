from app.extensions import db
from sqlalchemy import (
    CheckConstraint,
    UniqueConstraint,
    ForeignKeyConstraint
)


class DetalleVenta(db.Model):
    __tablename__ = "detalle_ventas"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    venta_id = db.Column(
        db.BigInteger,
        nullable=False
    )

    producto_id = db.Column(
        db.BigInteger,
        nullable=False
    )

    vendedor_id = db.Column(
        db.BigInteger,
        nullable=False
    )

    cantidad = db.Column(
        db.Integer,
        nullable=False
    )

    precio_unitario = db.Column(
        db.Numeric(12, 2),
        nullable=False
    )

    # PostgreSQL calcula automáticamente el subtotal.
    subtotal = db.Column(
        db.Numeric(14, 2),
        db.Computed(
            "cantidad * precio_unitario",
            persisted=True
        )
    )

    __table_args__ = (
        ForeignKeyConstraint(
            ["venta_id", "vendedor_id"],
            ["ventas.id", "ventas.vendedor_id"],
            ondelete="RESTRICT",
            name="fk_detalle_venta_vendedor"
        ),

        ForeignKeyConstraint(
            ["producto_id", "vendedor_id"],
            ["productos.id", "productos.vendedor_id"],
            ondelete="RESTRICT",
            name="fk_detalle_producto_vendedor"
        ),

        UniqueConstraint(
            "venta_id",
            "producto_id",
            name="uq_detalle_venta_producto"
        ),

        CheckConstraint(
            "cantidad > 0",
            name="ck_detalle_cantidad"
        ),

        CheckConstraint(
            "precio_unitario >= 0",
            name="ck_detalle_precio"
        ),
    )

    venta = db.relationship(
        "Venta",
        back_populates="detalles"
    )

    def __repr__(self):
        return f"<DetalleVenta {self.id}>"