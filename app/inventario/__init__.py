from flask import Blueprint

bp_inventario = Blueprint("inventario", __name__)

from app.inventario import routes