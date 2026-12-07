from datetime import datetime, timezone

from flask_login import UserMixin

from app.extensions import db


class Usuario(UserMixin, db.Model):

    __tablename__ = "usuarios"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    nombre = db.Column(
        db.String(120),
        nullable=False
    )

    correo = db.Column(
        db.String(150),
        unique=True,
        nullable=False
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False
    )

    telefono = db.Column(
        db.String(30)
    )

    rol = db.Column(
        db.String(20),
        nullable=False
    )

    estado = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    fecha_registro = db.Column(
        db.DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    vendedor = db.relationship(
        "Vendedor",
        back_populates="usuario",
        uselist=False
    )

    def __repr__(self):
        return f"<Usuario {self.correo}>"