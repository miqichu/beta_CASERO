from flask import Blueprint

bp_vendedores = Blueprint(
    "vendedores",
    __name__
)

from app.vendedores import routes