from app.extensions import db
from sqlalchemy.sql import func


class MovimientoInventario(db.Model):
    __tablename__ = "movimientos_inventario"

    id = db.Column(db.BigInteger, primary_key=True)

    producto_id = db.Column(
        db.BigInteger,
        db.ForeignKey("productos.id"),
        nullable=False
    )

    usuario_id = db.Column(
        db.BigInteger,
        db.ForeignKey("usuarios.id"),
        nullable=False
    )

    tipo = db.Column(
        db.String(20),
        nullable=False
    )

    cantidad = db.Column(
        db.Integer,
        nullable=False
    )

    stock_anterior = db.Column(
        db.Integer,
        nullable=False
    )

    stock_nuevo = db.Column(
        db.Integer,
        nullable=False
    )

    motivo = db.Column(
        db.Text,
        nullable=True
    )

    fecha = db.Column(
        db.DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    producto = db.relationship("Producto")
    usuario = db.relationship("Usuario")

    def __repr__(self):
        return f"<MovimientoInventario {self.id} - {self.tipo}>"