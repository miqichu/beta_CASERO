
from sqlalchemy.sql import func

from app.extensions import db


class Conversacion(db.Model):

    __tablename__ = "conversaciones"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    cliente_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    vendedor_id = db.Column(
        db.BigInteger,
        db.ForeignKey("vendedores.id"),
        nullable=False
    )

    producto_id = db.Column(
        db.BigInteger,
        nullable=True
    )

    estado = db.Column(
        db.String(20),
        nullable=False,
        default="abierta"
    )

    fecha_creacion = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    # Usuario comprador
    cliente = db.relationship(
        "Usuario",
        foreign_keys=[cliente_id]
    )

    # Vendedor propietario de la tienda
    vendedor = db.relationship(
        "Vendedor",
        foreign_keys=[vendedor_id]
    )

    # Mensajes de esta conversación
    mensajes = db.relationship(
        "Mensaje",
        back_populates="conversacion",
        order_by="Mensaje.fecha_envio"
    )

    def __repr__(self):
        return f"<Conversacion {self.id}>"
