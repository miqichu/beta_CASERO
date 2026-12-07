
import re
import unicodedata
from functools import wraps

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort
)

from flask_login import login_required, current_user

from app.extensions import db
from app.models import Vendedor, Producto
from app.vendedores import bp_vendedores


# Comprobar que el usuario sea vendedor
def vendedor_required(func):

    @wraps(func)
    @login_required
    def decorador(*args, **kwargs):

        if current_user.rol != "vendedor":
            abort(403)

        if not current_user.vendedor:
            abort(403)

        return func(*args, **kwargs)

    return decorador


# Generar slug para la tienda
def crear_slug(nombre):

    texto = unicodedata.normalize("NFKD", nombre)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = texto.lower().strip()
    texto = re.sub(r"[^a-z0-9]+", "-", texto)

    return texto.strip("-")


# Generar un slug único
def slug_disponible(nombre, vendedor_id):

    base = crear_slug(nombre) or "tienda"
    slug = base
    contador = 1

    while True:

        existente = Vendedor.query.filter_by(
            slug=slug
        ).first()

        if existente is None or existente.id == vendedor_id:
            return slug

        slug = f"{base}-{contador}"
        contador += 1


# Panel principal del vendedor
@bp_vendedores.route("/vendedor/panel")
@vendedor_required
def panel():

    vendedor = current_user.vendedor

    return render_template(
        "vendedores/panel.html",
        vendedor=vendedor
    )


# Editar información de la tienda
@bp_vendedores.route(
    "/vendedor/editar-tienda",
    methods=["GET", "POST"]
)
@vendedor_required
def editar_tienda():

    vendedor = current_user.vendedor

    if request.method == "POST":

        nombre_tienda = request.form.get(
            "nombre_tienda", ""
        ).strip()

        descripcion = request.form.get(
            "descripcion", ""
        ).strip()

        direccion = request.form.get(
            "direccion", ""
        ).strip()

        if not nombre_tienda:

            flash(
                "El nombre de la tienda es obligatorio.",
                "danger"
            )

            return redirect(
                url_for("vendedores.editar_tienda")
            )

        if len(nombre_tienda) > 120:

            flash(
                "El nombre de la tienda es demasiado largo.",
                "danger"
            )

            return redirect(
                url_for("vendedores.editar_tienda")
            )

        try:

            vendedor.nombre_tienda = nombre_tienda
            vendedor.descripcion = descripcion
            vendedor.direccion = direccion

            vendedor.slug = slug_disponible(
                nombre_tienda,
                vendedor.id
            )

            db.session.commit()

            flash(
                "La información de tu tienda fue actualizada.",
                "success"
            )

            return redirect(
                url_for("vendedores.panel")
            )

        except Exception:

            db.session.rollback()

            flash(
                "No se pudo actualizar la tienda.",
                "danger"
            )

    return render_template(
        "vendedores/editar_tienda.html",
        vendedor=vendedor
    )


# Página pública de la tienda con buscador
@bp_vendedores.route("/tienda/<slug>")
def tienda_publica(slug):

    vendedor = Vendedor.query.filter_by(
        slug=slug
    ).first_or_404()

    # Obtener búsqueda del comprador
    busqueda = request.args.get(
        "q", ""
    ).strip()

    # Consultar productos publicados de esta tienda
    consulta = Producto.query.filter_by(
        vendedor_id=vendedor.id,
        estado="publicado"
    )

    # Buscar por nombre o descripción
    if busqueda:

        patron = f"%{busqueda}%"

        consulta = consulta.filter(
            db.or_(
                Producto.nombre.ilike(patron),
                Producto.descripcion.ilike(patron)
            )
        )

    # Ordenar resultados
    productos = consulta.order_by(
        Producto.fecha_publicacion.desc()
    ).all()

    return render_template(
        "vendedores/tienda_publica.html",
        vendedor=vendedor,
        productos=productos,
        busqueda=busqueda
    )
