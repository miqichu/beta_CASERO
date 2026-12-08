
from sqlalchemy.sql import func

from app.extensions import db


class Mensaje(db.Model):

    __tablename__ = "mensajes"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    conversacion_id = db.Column(
        db.BigInteger,
        db.ForeignKey("conversaciones.id"),
        nullable=False
    )

    remitente_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    contenido = db.Column(
        db.Text,
        nullable=False
    )

    fecha_envio = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    leido = db.Column(
        db.Boolean,
        nullable=False,
        default=False,
        server_default=db.text("false")
    )

    conversacion = db.relationship(
        "Conversacion",
        back_populates="mensajes"
    )

    remitente = db.relationship(
        "Usuario",
        foreign_keys=[remitente_id]
    )

    def __repr__(self):
        return f"<Mensaje {self.id}>"
