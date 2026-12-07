
from datetime import datetime, timezone

from app.extensions import db


class Vendedor(db.Model):

    __tablename__ = "vendedores"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    usuario_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )

    nombre_tienda = db.Column(
        db.String(120),
        nullable=False
    )

    slug = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    descripcion = db.Column(
        db.Text
    )

    logo = db.Column(
        db.String(255)
    )

    direccion = db.Column(
        db.String(255)
    )

    fecha_creacion = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    usuario = db.relationship(
        "Usuario",
        back_populates="vendedor"
    )

    # Relación con los productos
    productos = db.relationship(
        "Producto",
        back_populates="vendedor"
    )

    def __repr__(self):
        return f"<Vendedor {self.nombre_tienda}>"
