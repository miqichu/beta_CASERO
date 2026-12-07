from functools import wraps
from flask import request, current_app
from decimal import Decimal, InvalidOperation
from sqlalchemy.exc import SQLAlchemyError

from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.extensions import db
from app.inventario import bp_inventario
from app.models import Producto, Inventario, MovimientoInventario


def vendedor_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))

        if current_user.rol != "vendedor" or not current_user.vendedor:
            flash("Acceso permitido solamente a vendedores.", "danger")
            return redirect(url_for("index"))

        return view(*args, **kwargs)

    return wrapped_view


@bp_inventario.route("/vendedor/inventario")
@login_required
@vendedor_required
def listar_inventario():

    productos = Producto.query.filter_by(
        vendedor_id=current_user.vendedor.id
    ).order_by(Producto.nombre).all()

    inventarios = []

    for producto in productos:
        inventario = Inventario.query.filter_by(
            producto_id=producto.id
        ).first()

        if inventario:
            inventarios.append({
                "producto": producto,
                "inventario": inventario
            })

    total_productos = len(inventarios)

    unidades_totales = sum(
        item["inventario"].cantidad
        for item in inventarios
    )

    stock_bajo = sum(
        1 for item in inventarios
        if item["inventario"].cantidad <= item["inventario"].stock_minimo
    )

    return render_template(
        "inventario/listar.html",
        inventarios=inventarios,
        total_productos=total_productos,
        unidades_totales=unidades_totales,
        stock_bajo=stock_bajo
    )


@bp_inventario.route("/vendedor/inventario/historial")
@login_required
@vendedor_required
def historial_movimientos():

    movimientos = (
        MovimientoInventario.query
        .join(Producto)
        .filter(
            Producto.vendedor_id == current_user.vendedor.id
        )
        .order_by(MovimientoInventario.fecha.desc())
        .all()
    )

    return render_template(
        "inventario/historial.html",
        movimientos=movimientos
    )
    
@bp_inventario.route(
    "/vendedor/inventario/movimiento/<int:producto_id>",
    methods=["GET", "POST"]
)
@login_required
@vendedor_required
def registrar_movimiento(producto_id):

    producto = Producto.query.filter_by(
        id=producto_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    inventario = Inventario.query.filter_by(
        producto_id=producto.id
    ).first_or_404()

    if request.method == "POST":

        tipo = request.form.get("tipo", "").strip()
        cantidad_texto = request.form.get("cantidad", "").strip()
        motivo = request.form.get("motivo", "").strip()

        if tipo not in ("entrada", "salida", "ajuste"):
            flash("Selecciona un tipo de movimiento válido.", "danger")
            return redirect(url_for(
                "inventario.registrar_movimiento",
                producto_id=producto.id
            ))

        try:
            cantidad = int(cantidad_texto)

            if cantidad <= 0:
                raise ValueError

        except (ValueError, TypeError):
            flash("La cantidad debe ser un número entero mayor que cero.", "danger")
            return redirect(url_for(
                "inventario.registrar_movimiento",
                producto_id=producto.id
            ))

        try:
            # Bloqueamos la fila para evitar cambios simultáneos
            # sobre el mismo inventario.
            inventario = (
                Inventario.query
                .filter_by(producto_id=producto.id)
                .with_for_update()
                .first_or_404()
            )

            stock_anterior = inventario.cantidad
            reservado = inventario.stock_reservado_subasta

            if tipo == "entrada":
                stock_nuevo = stock_anterior + cantidad

            elif tipo == "salida":
                disponible = stock_anterior - reservado

                if cantidad > disponible:
                    flash(
                        f"Solo tienes {disponible} unidades disponibles. "
                        "No puedes retirar unidades reservadas.",
                        "danger"
                    )
                    return redirect(url_for(
                        "inventario.registrar_movimiento",
                        producto_id=producto.id
                    ))

                stock_nuevo = stock_anterior - cantidad

            else:
                # En un ajuste, la cantidad ingresada representa
                # el nuevo stock total que existe físicamente.
                stock_nuevo = cantidad

                if stock_nuevo < reservado:
                    flash(
                        f"No puedes ajustar el stock por debajo de "
                        f"las {reservado} unidades reservadas.",
                        "danger"
                    )
                    return redirect(url_for(
                        "inventario.registrar_movimiento",
                        producto_id=producto.id
                    ))

            diferencia = abs(stock_nuevo - stock_anterior)

            if diferencia == 0:
                flash("El inventario ya tiene esa cantidad. No hay cambios.", "warning")
                return redirect(url_for("inventario.listar_inventario"))

            inventario.cantidad = stock_nuevo

            movimiento = MovimientoInventario(
                producto_id=producto.id,
                usuario_id=current_user.id,
                tipo=tipo,
                cantidad=diferencia,
                stock_anterior=stock_anterior,
                stock_nuevo=stock_nuevo,
                motivo=motivo or None
            )

            db.session.add(movimiento)
            db.session.commit()

            flash("Movimiento de inventario registrado correctamente.", "success")
            return redirect(url_for("inventario.listar_inventario"))

        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception(
                "Error al registrar movimiento de inventario"
            )
            flash("No se pudo registrar el movimiento. Inténtalo nuevamente.", "danger")

    return render_template(
        "inventario/movimiento.html",
        producto=producto,
        inventario=inventario
    )
    

# ==========================================================
# PARTE 3: ALERTAS DE STOCK BAJO
# ==========================================================

@bp_inventario.route("/vendedor/inventario/stock-bajo")
@login_required
@vendedor_required
def stock_bajo():

    # Obtener los productos del vendedor y su inventario
    registros = (
        db.session.query(Producto, Inventario)
        .join(
            Inventario,
            Inventario.producto_id == Producto.id
        )
        .filter(
            Producto.vendedor_id == current_user.vendedor.id
        )
        .order_by(Producto.nombre.asc())
        .all()
    )

    productos_stock_bajo = []
    productos_agotados = []

    for producto, inventario in registros:

        stock_disponible = (
            inventario.cantidad -
            inventario.stock_reservado_subasta
        )

        # Productos sin unidades disponibles
        if stock_disponible <= 0:
            productos_agotados.append({
                "producto": producto,
                "inventario": inventario,
                "stock_disponible": stock_disponible
            })

        # Productos que llegaron al mínimo configurado
        elif stock_disponible <= inventario.stock_minimo:
            productos_stock_bajo.append({
                "producto": producto,
                "inventario": inventario,
                "stock_disponible": stock_disponible
            })

    return render_template(
        "inventario/stock_bajo.html",
        productos_stock_bajo=productos_stock_bajo,
        productos_agotados=productos_agotados
    )