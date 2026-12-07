
import os
import uuid
from decimal import Decimal, InvalidOperation
from functools import wraps
from app.models import Vendedor

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash,
    abort,
    current_app
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models import Producto, Categoria, Inventario
from app.productos import bp_productos


EXTENSIONES_PERMITIDAS = {"png", "jpg", "jpeg", "webp"}


def vendedor_required(func):
    @wraps(func)
    @login_required
    def decorador(*args, **kwargs):
        if current_user.rol != "vendedor" or not current_user.vendedor:
            abort(403)

        return func(*args, **kwargs)

    return decorador


def extension_permitida(nombre):
    return (
        "." in nombre
        and nombre.rsplit(".", 1)[1].lower()
        in EXTENSIONES_PERMITIDAS
    )


def guardar_imagen(archivo):
    if not archivo or not archivo.filename:
        return None

    if not extension_permitida(archivo.filename):
        raise ValueError(
            "Formato no permitido. Usa PNG, JPG, JPEG o WEBP."
        )

    nombre_seguro = secure_filename(archivo.filename)
    extension = nombre_seguro.rsplit(".", 1)[1].lower()
    nombre_final = f"{uuid.uuid4().hex}.{extension}"

    carpeta = os.path.join(
        current_app.root_path,
        "..",
        "static",
        "uploads",
        "products"
    )

    os.makedirs(carpeta, exist_ok=True)

    ruta = os.path.join(carpeta, nombre_final)
    archivo.save(ruta)

    return f"uploads/products/{nombre_final}"


@bp_productos.route("/vendedor/productos")
@vendedor_required
def listar_productos():
    productos = (
        Producto.query
        .filter_by(vendedor_id=current_user.vendedor.id)
        .order_by(Producto.id.desc())
        .all()
    )

    return render_template(
        "productos/listar.html",
        productos=productos
    )


@bp_productos.route(
    "/vendedor/productos/nuevo",
    methods=["GET", "POST"]
)
@vendedor_required
def nuevo_producto():
    categorias = (
        Categoria.query
        .filter_by(estado=True)
        .order_by(Categoria.nombre)
        .all()
    )

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        categoria_id = request.form.get("categoria_id", "")
        precio_texto = request.form.get("precio", "").strip()
        cantidad_texto = request.form.get("cantidad", "").strip()
        stock_minimo_texto = request.form.get(
            "stock_minimo", "0"
        ).strip()
        estado = request.form.get("estado", "borrador")

        if not nombre or not categoria_id or not precio_texto:
            flash("Completa los campos obligatorios.", "danger")
            return redirect(url_for("productos.nuevo_producto"))

        if len(nombre) > 150:
            flash("El nombre no puede superar 150 caracteres.", "danger")
            return redirect(url_for("productos.nuevo_producto"))

        if estado not in ("borrador", "publicado"):
            flash("El estado seleccionado no es válido.", "danger")
            return redirect(url_for("productos.nuevo_producto"))

        try:
            precio = Decimal(precio_texto)
            cantidad = int(cantidad_texto)
            stock_minimo = int(stock_minimo_texto)
            categoria_id = int(categoria_id)

            if not precio.is_finite() or precio <= 0:
                raise ValueError

            if cantidad < 0 or stock_minimo < 0:
                raise ValueError

        except (InvalidOperation, ValueError, TypeError):
            flash(
                "Revisa el precio, la cantidad y el stock mínimo.",
                "danger"
            )
            return redirect(url_for("productos.nuevo_producto"))

        categoria = db.session.get(Categoria, categoria_id)

        if not categoria or not categoria.estado:
            flash("La categoría seleccionada no existe o está inactiva.", "danger")
            return redirect(url_for("productos.nuevo_producto"))

        archivo = request.files.get("imagen")

        try:
            imagen = guardar_imagen(archivo)

            producto = Producto(
                vendedor_id=current_user.vendedor.id,
                categoria_id=categoria.id,
                nombre=nombre,
                descripcion=descripcion,
                precio=precio,
                imagen=imagen,
                estado=estado
            )

            db.session.add(producto)
            db.session.flush()

            inventario = Inventario(
                producto_id=producto.id,
                cantidad=cantidad,
                stock_minimo=stock_minimo,
                stock_reservado_subasta=0
            )

            db.session.add(inventario)
            db.session.commit()

            flash("Producto registrado correctamente.", "success")
            return redirect(url_for("productos.listar_productos"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except IntegrityError:
            db.session.rollback()
            flash("No se pudo guardar el producto. Revisa los datos.", "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception("Error al registrar producto")
            flash("Ocurrió un error al guardar el producto.", "danger")

    return render_template(
        "productos/nuevo.html",
        categorias=categorias
    )

@bp_productos.route("/vendedor/productos/editar/<int:producto_id>", methods=["GET", "POST"])
@login_required
@vendedor_required
def editar_producto(producto_id):
    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    categorias = Categoria.query.filter_by(estado=True).order_by(
        Categoria.nombre
    ).all()

    if producto.estado == "en_subasta":
        flash("No puedes editar un producto que está en subasta.", "warning")
        return redirect(url_for("productos.listar_productos"))

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        categoria_id = request.form.get("categoria_id", type=int)
        precio_texto = request.form.get("precio", "").strip()

        if not nombre or not categoria_id or not precio_texto:
            flash("Completa los campos obligatorios.", "danger")
            return render_template(
                "productos/editar.html",
                producto=producto,
                categorias=categorias
            )

        categoria = Categoria.query.filter_by(
            id=categoria_id,
            estado=True
        ).first()

        if not categoria:
            flash("Selecciona una categoría válida.", "danger")
            return render_template(
                "productos/editar.html",
                producto=producto,
                categorias=categorias
            )

        try:
            precio = Decimal(precio_texto)

            if not precio.is_finite() or precio <= 0:
                raise ValueError

            producto.nombre = nombre
            producto.descripcion = descripcion
            producto.categoria_id = categoria.id
            producto.precio = precio

            nueva_imagen = request.files.get("imagen")
            if nueva_imagen and nueva_imagen.filename:
                producto.imagen = guardar_imagen(nueva_imagen)

            db.session.commit()
            flash("Producto actualizado correctamente.", "success")
            return redirect(url_for("productos.listar_productos"))

        except (InvalidOperation, ValueError):
            db.session.rollback()
            flash("El precio ingresado no es válido.", "danger")
        except Exception:
            db.session.rollback()
            current_app.logger.exception("Error al editar producto")
            flash("Ocurrió un error al actualizar el producto.", "danger")

    return render_template(
        "productos/editar.html",
        producto=producto,
        categorias=categorias
    )


@bp_productos.route(
    "/vendedor/productos/publicar/<int:producto_id>",
    methods=["POST"]
)
@login_required
@vendedor_required
def publicar_producto(producto_id):
    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    if producto.estado not in ("borrador", "pausado"):
        flash("Este producto no se puede publicar en su estado actual.", "warning")
        return redirect(url_for("productos.listar_productos"))

    inventario = Inventario.query.filter_by(
        producto_id=producto.id
    ).first()

    if not inventario or inventario.cantidad <= inventario.stock_reservado_subasta:
        flash("No hay unidades disponibles para publicar este producto.", "warning")
        return redirect(url_for("productos.listar_productos"))

    try:
        producto.estado = "publicado"
        db.session.commit()
        flash("Producto publicado correctamente.", "success")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al publicar producto")
        flash("No se pudo publicar el producto.", "danger")

    return redirect(url_for("productos.listar_productos"))


@bp_productos.route(
    "/vendedor/productos/pausar/<int:producto_id>",
    methods=["POST"]
)
@login_required
@vendedor_required
def pausar_producto(producto_id):
    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    if producto.estado != "publicado":
        flash("Solo puedes pausar productos publicados.", "warning")
        return redirect(url_for("productos.listar_productos"))

    try:
        producto.estado = "pausado"
        db.session.commit()
        flash("Producto pausado correctamente.", "success")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al pausar producto")
        flash("No se pudo pausar el producto.", "danger")

    return redirect(url_for("productos.listar_productos"))


@bp_productos.route(
    "/vendedor/productos/desactivar/<int:producto_id>",
    methods=["POST"]
)
@login_required
@vendedor_required
def desactivar_producto(producto_id):
    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    if producto.estado == "en_subasta":
        flash("No puedes desactivar un producto que está en subasta.", "warning")
        return redirect(url_for("productos.listar_productos"))

    try:
        # Se devuelve a borrador para retirarlo de la tienda pública.
        # No se elimina el registro ni su inventario.
        producto.estado = "borrador"
        db.session.commit()
        flash("Producto desactivado. Ahora está en borrador.", "success")
    except Exception:
        db.session.rollback()
        current_app.logger.exception("Error al desactivar producto")
        flash("No se pudo desactivar el producto.", "danger")

    return redirect(url_for("productos.listar_productos"))

@bp_productos.route("/tienda/<slug>/producto/<int:producto_id>")
def detalle_producto(slug, producto_id):
    vendedor = Vendedor.query.filter_by(
        slug=slug
    ).first_or_404()

    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=vendedor.id,
        estado="publicado"
    ).first_or_404()

    return render_template(
        "productos/detalle.html",
        producto=producto,
        vendedor=vendedor
    )