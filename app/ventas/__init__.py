from flask import Blueprint

bp_ventas = Blueprint("ventas", __name__)

from app.ventas import routes