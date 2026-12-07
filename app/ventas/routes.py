
from functools import wraps
from decimal import Decimal, InvalidOperation
from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request,
    current_app
)

from flask_login import login_required, current_user

from app.extensions import db
from app.models import (
    Producto,
    Inventario,
    Venta,
    DetalleVenta,
    MovimientoInventario
)
from app.ventas import bp_ventas


ZONA_BOLIVIA = ZoneInfo("America/La_Paz")


def vendedor_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):

        if not current_user.is_authenticated:
            return redirect(url_for("auth.login"))

        if current_user.rol != "vendedor" or not current_user.vendedor:
            flash("Acceso exclusivo para vendedores.", "danger")
            return redirect(url_for("index"))

        return view(*args, **kwargs)

    return wrapped_view


@bp_ventas.route("/vendedor/ventas")
@login_required
@vendedor_required
def listar_ventas():

    vendedor_id = current_user.vendedor.id

    # Recibir fechas desde el formulario.
    fecha_desde_texto = request.args.get("desde", "").strip()
    fecha_hasta_texto = request.args.get("hasta", "").strip()

    fecha_desde = None
    fecha_hasta = None

    try:
        if fecha_desde_texto:
            fecha_desde = date.fromisoformat(fecha_desde_texto)

        if fecha_hasta_texto:
            fecha_hasta = date.fromisoformat(fecha_hasta_texto)

        if fecha_desde and fecha_hasta and fecha_desde > fecha_hasta:
            flash(
                "La fecha inicial no puede ser posterior a la fecha final.",
                "warning"
            )
            return redirect(url_for("ventas.listar_ventas"))

    except ValueError:
        flash("Las fechas ingresadas no son válidas.", "warning")
        return redirect(url_for("ventas.listar_ventas"))

    # Consultar exclusivamente las ventas del vendedor actual.
    consulta = Venta.query.filter_by(
        vendedor_id=vendedor_id
    )

    # Aplicar filtro desde el inicio del día seleccionado.
    if fecha_desde:
        inicio = datetime.combine(
            fecha_desde,
            time.min,
            tzinfo=ZONA_BOLIVIA
        )

        consulta = consulta.filter(
            Venta.fecha_venta >= inicio
        )

    # Aplicar filtro hasta el final del día seleccionado.
    # Se utiliza el inicio del día siguiente para incluir
    # todas las ventas del último día.
    if fecha_hasta:
        dia_siguiente = fecha_hasta + timedelta(days=1)

        limite = datetime.combine(
            dia_siguiente,
            time.min,
            tzinfo=ZONA_BOLIVIA
        )

        consulta = consulta.filter(
            Venta.fecha_venta < limite
        )

    # Obtener las ventas filtradas.
    ventas = (
        consulta
        .order_by(Venta.fecha_venta.desc())
        .all()
    )

    # Calcular estadísticas del período seleccionado.
    total_ventas = len(ventas)

    ingresos_totales = sum(
        (venta.total for venta in ventas),
        Decimal("0.00")
    )

    # Consultar cuántas ventas se realizaron hoy.
    hoy = datetime.now(ZONA_BOLIVIA).date()

    inicio_hoy = datetime.combine(
        hoy,
        time.min,
        tzinfo=ZONA_BOLIVIA
    )

    inicio_manana = datetime.combine(
        hoy + timedelta(days=1),
        time.min,
        tzinfo=ZONA_BOLIVIA
    )

    ventas_hoy = Venta.query.filter(
        Venta.vendedor_id == vendedor_id,
        Venta.fecha_venta >= inicio_hoy,
        Venta.fecha_venta < inicio_manana
    ).count()

    return render_template(
        "ventas/listar.html",
        ventas=ventas,
        total_ventas=total_ventas,
        ingresos_totales=ingresos_totales,
        ventas_hoy=ventas_hoy,
        fecha_desde=fecha_desde_texto,
        fecha_hasta=fecha_hasta_texto
    )


@bp_ventas.route("/vendedor/ventas/<int:venta_id>")
@login_required
@vendedor_required
def detalle_venta(venta_id):

    venta = Venta.query.filter_by(
        id=venta_id,
        vendedor_id=current_user.vendedor.id
    ).first_or_404()

    return render_template(
        "ventas/detalle.html",
        venta=venta
    )


@bp_ventas.route("/vendedor/ventas/nueva", methods=["GET", "POST"])
@login_required
@vendedor_required
def nueva_venta():

    if request.method == "POST":

        nombre_cliente = request.form.get(
            "nombre_cliente", ""
        ).strip()

        metodo_pago = request.form.get(
            "metodo_pago", ""
        ).strip()

        producto_ids = request.form.getlist("producto_id")
        cantidades = request.form.getlist("cantidad")

        metodos_validos = {
            "efectivo",
            "transferencia",
            "tarjeta",
            "otro"
        }

        if not nombre_cliente:
            flash("Debes ingresar el nombre del cliente.", "warning")
            return redirect(url_for("ventas.nueva_venta"))

        if metodo_pago not in metodos_validos:
            flash("Selecciona un método de pago válido.", "warning")
            return redirect(url_for("ventas.nueva_venta"))

        if not producto_ids or len(producto_ids) != len(cantidades):
            flash("Agrega al menos un producto a la venta.", "warning")
            return redirect(url_for("ventas.nueva_venta"))

        try:
            lineas = []

            for producto_id_texto, cantidad_texto in zip(
                producto_ids, cantidades
            ):

                producto_id = int(producto_id_texto)
                cantidad = int(cantidad_texto)

                if producto_id <= 0 or cantidad <= 0:
                    raise ValueError

                lineas.append((producto_id, cantidad))

            ids = [producto_id for producto_id, cantidad in lineas]

            if len(ids) != len(set(ids)):
                flash(
                    "No repitas productos. Modifica la cantidad en una sola fila.",
                    "warning"
                )
                return redirect(url_for("ventas.nueva_venta"))

        except (ValueError, TypeError):
            flash("Revisa los productos y cantidades ingresados.", "danger")
            return redirect(url_for("ventas.nueva_venta"))

        try:
            vendedor_id = current_user.vendedor.id
            ids_productos = [producto_id for producto_id, cantidad in lineas]

            productos = (
                Producto.query
                .filter(
                    Producto.id.in_(ids_productos),
                    Producto.vendedor_id == vendedor_id,
                    Producto.estado == "publicado"
                )
                .all()
            )

            productos_por_id = {
                producto.id: producto for producto in productos
            }

            if len(productos_por_id) != len(ids_productos):
                flash(
                    "Uno o más productos no pertenecen a tu tienda "
                    "o ya no están publicados.",
                    "danger"
                )
                return redirect(url_for("ventas.nueva_venta"))

            inventarios = (
                Inventario.query
                .filter(Inventario.producto_id.in_(ids_productos))
                .order_by(Inventario.producto_id)
                .with_for_update()
                .all()
            )

            inventarios_por_producto = {
                inventario.producto_id: inventario
                for inventario in inventarios
            }

            if len(inventarios_por_producto) != len(ids_productos):
                flash(
                    "No se encontró el inventario de todos los productos.",
                    "danger"
                )
                return redirect(url_for("ventas.nueva_venta"))

            total = Decimal("0.00")
            detalles_preparados = []

            for producto_id, cantidad in lineas:

                producto = productos_por_id[producto_id]
                inventario = inventarios_por_producto[producto_id]

                disponible = (
                    inventario.cantidad -
                    inventario.stock_reservado_subasta
                )

                if cantidad > disponible:
                    db.session.rollback()
                    flash(
                        f"No hay suficientes unidades de {producto.nombre}. "
                        f"Disponibles: {disponible}.",
                        "warning"
                    )
                    return redirect(url_for("ventas.nueva_venta"))

                precio = Decimal(str(producto.precio))

                if not precio.is_finite() or precio < 0:
                    raise ValueError("Precio de producto no válido.")

                total += precio * cantidad

                detalles_preparados.append({
                    "producto": producto,
                    "inventario": inventario,
                    "cantidad": cantidad,
                    "precio": precio
                })

            venta = Venta(
                vendedor_id=vendedor_id,
                cliente_id=None,
                nombre_cliente=nombre_cliente,
                total=total,
                metodo_pago=metodo_pago,
                estado="registrada"
            )

            db.session.add(venta)
            db.session.flush()

            for item in detalles_preparados:

                producto = item["producto"]
                inventario = item["inventario"]
                cantidad = item["cantidad"]
                precio = item["precio"]

                stock_anterior = inventario.cantidad
                stock_nuevo = stock_anterior - cantidad

                inventario.cantidad = stock_nuevo

                detalle = DetalleVenta(
                    venta_id=venta.id,
                    producto_id=producto.id,
                    vendedor_id=vendedor_id,
                    cantidad=cantidad,
                    precio_unitario=precio
                )

                movimiento = MovimientoInventario(
                    producto_id=producto.id,
                    usuario_id=current_user.id,
                    tipo="salida",
                    cantidad=cantidad,
                    stock_anterior=stock_anterior,
                    stock_nuevo=stock_nuevo,
                    motivo=f"Venta #{venta.id}"
                )

                db.session.add(detalle)
                db.session.add(movimiento)

            db.session.commit()

            flash(
                f"Venta #{venta.id} registrada correctamente. "
                f"Total: Bs {total:.2f}",
                "success"
            )

            return redirect(url_for("ventas.listar_ventas"))

        except (InvalidOperation, ValueError) as error:
            db.session.rollback()
            flash(f"No se pudo registrar la venta: {error}", "danger")

        except Exception:
            db.session.rollback()
            current_app.logger.exception(
                "Error al registrar una venta"
            )
            flash(
                "Ocurrió un error al registrar la venta. "
                "No se guardaron los cambios.",
                "danger"
            )

        return redirect(url_for("ventas.nueva_venta"))

    productos = (
        db.session.query(Producto, Inventario)
        .join(
            Inventario,
            Inventario.producto_id == Producto.id
        )
        .filter(
            Producto.vendedor_id == current_user.vendedor.id,
            Producto.estado == "publicado"
        )
        .order_by(Producto.nombre.asc())
        .all()
    )

    productos_disponibles = []

    for producto, inventario in productos:

        disponible = (
            inventario.cantidad -
            inventario.stock_reservado_subasta
        )

        if disponible > 0:
            productos_disponibles.append({
                "producto": producto,
                "stock_disponible": disponible
            })

    return render_template(
        "ventas/nueva.html",
        productos=productos_disponibles
    )
