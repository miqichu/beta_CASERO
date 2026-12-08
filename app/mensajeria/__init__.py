
from flask import Blueprint

bp_mensajeria = Blueprint(
    "mensajeria",
    __name__
)

from app.mensajeria import routes
