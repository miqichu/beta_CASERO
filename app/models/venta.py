from app.extensions import db
from sqlalchemy.sql import func
from sqlalchemy import CheckConstraint, UniqueConstraint


class Venta(db.Model):
    __tablename__ = "ventas"

    id = db.Column(db.BigInteger, primary_key=True)

    vendedor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("vendedores.id", ondelete="RESTRICT"),
        nullable=False
    )

    cliente_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id", ondelete="RESTRICT"),
        nullable=True
    )

    nombre_cliente = db.Column(
        db.String(120),
        nullable=True
    )

    total = db.Column(
        db.Numeric(12, 2),
        nullable=False,
        default=0
    )

    metodo_pago = db.Column(
        db.String(30),
        nullable=False,
        default="otro"
    )

    observaciones = db.Column(
        db.Text,
        nullable=True
    )

    estado = db.Column(
        db.String(20),
        nullable=False,
        default="registrada"
    )

    fecha_venta = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint(
            "id",
            "vendedor_id",
            name="uq_ventas_id_vendedor"
        ),
        CheckConstraint(
            "cliente_id IS NOT NULL OR nombre_cliente IS NOT NULL",
            name="ck_ventas_cliente"
        ),
    )

    detalles = db.relationship(
        "DetalleVenta",
        back_populates="venta"
    )

    def __repr__(self):
        return f"<Venta {self.id} - Total: {self.total}>"