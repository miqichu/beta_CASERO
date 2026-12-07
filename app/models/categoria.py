
from app.extensions import db


class Categoria(db.Model):

    __tablename__ = "categorias"

    id = db.Column(
        db.BigInteger,
        primary_key=True
    )

    nombre = db.Column(
        db.String(100),
        unique=True,
        nullable=False
    )

    descripcion = db.Column(
        db.Text
    )

    estado = db.Column(
        db.Boolean,
        nullable=False,
        default=True
    )

    productos = db.relationship(
        "Producto",
        back_populates="categoria"
    )

    def __repr__(self):
        return f"<Categoria {self.nombre}>"
