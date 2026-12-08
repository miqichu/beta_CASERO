
from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    abort,
    request
)

from flask_login import login_required, current_user

from app.extensions import db
from app.models import Producto, Conversacion, Mensaje
from app.mensajeria import bp_mensajeria


# Iniciar o recuperar una conversación
@bp_mensajeria.route(
    "/contactar/<int:producto_id>",
    methods=["POST"]
)
@login_required
def iniciar_conversacion(producto_id):

    if current_user.rol != "cliente":
        abort(403)

    producto = Producto.query.filter_by(
        id=producto_id,
        estado="publicado"
    ).first_or_404()

    vendedor_id = producto.vendedor_id

    try:
        conversacion = Conversacion.query.filter_by(
            cliente_id=current_user.id,
            vendedor_id=vendedor_id,
            producto_id=producto.id,
            estado="abierta"
        ).first()

        if conversacion is None:
            conversacion = Conversacion(
                cliente_id=current_user.id,
                vendedor_id=vendedor_id,
                producto_id=producto.id,
                estado="abierta"
            )

            db.session.add(conversacion)
            db.session.commit()

            flash(
                "¡Conversación iniciada! Ya puedes contactar al vendedor.",
                "success"
            )
        else:
            flash(
                "Ya tienes una conversación abierta sobre este producto.",
                "info"
            )

        return redirect(
            url_for(
                "mensajeria.ver_conversacion",
                conversacion_id=conversacion.id
            )
        )

    except Exception:
        db.session.rollback()

        flash(
            "No se pudo iniciar la conversación. Intenta nuevamente.",
            "danger"
        )

        return redirect(
            url_for(
                "productos.detalle_producto",
                slug=producto.vendedor.slug,
                producto_id=producto.id
            )
        )


# Ver una conversación
@bp_mensajeria.route(
    "/conversacion/<int:conversacion_id>"
)
@login_required
def ver_conversacion(conversacion_id):

    conversacion = Conversacion.query.get_or_404(
        conversacion_id
    )

    es_cliente = (
        conversacion.cliente_id == current_user.id
    )

    vendedor_actual = getattr(
        current_user,
        "vendedor",
        None
    )

    es_vendedor = (
        vendedor_actual is not None
        and vendedor_actual.id == conversacion.vendedor_id
    )

    if not es_cliente and not es_vendedor:
        abort(403)

    producto = Producto.query.get_or_404(
        conversacion.producto_id
    )

    mensajes = Mensaje.query.filter_by(
        conversacion_id=conversacion.id
    ).order_by(
        Mensaje.fecha_envio.asc()
    ).all()

    return render_template(
        "mensajeria/conversacion.html",
        conversacion=conversacion,
        producto=producto,
        mensajes=mensajes
    )


# Enviar un mensaje
@bp_mensajeria.route(
    "/conversacion/<int:conversacion_id>/enviar",
    methods=["POST"]
)
@login_required
def enviar_mensaje(conversacion_id):

    conversacion = Conversacion.query.get_or_404(
        conversacion_id
    )

    es_cliente = (
        conversacion.cliente_id == current_user.id
    )

    vendedor_actual = getattr(
        current_user,
        "vendedor",
        None
    )

    es_vendedor = (
        vendedor_actual is not None
        and vendedor_actual.id == conversacion.vendedor_id
    )

    if not es_cliente and not es_vendedor:
        abort(403)

    if conversacion.estado != "abierta":
        flash(
            "Esta conversación está cerrada y no permite nuevos mensajes.",
            "warning"
        )
        return redirect(
            url_for(
                "mensajeria.ver_conversacion",
                conversacion_id=conversacion.id
            )
        )

    contenido = request.form.get(
        "contenido",
        ""
    ).strip()

    if not contenido:
        flash(
            "Escribe un mensaje antes de enviarlo.",
            "warning"
        )
        return redirect(
            url_for(
                "mensajeria.ver_conversacion",
                conversacion_id=conversacion.id
            )
        )

    if len(contenido) > 2000:
        flash(
            "El mensaje no puede superar los 2000 caracteres.",
            "warning"
        )
        return redirect(
            url_for(
                "mensajeria.ver_conversacion",
                conversacion_id=conversacion.id
            )
        )

    try:
        nuevo_mensaje = Mensaje(
            conversacion_id=conversacion.id,
            remitente_id=current_user.id,
            contenido=contenido,
            leido=False
        )

        db.session.add(nuevo_mensaje)
        db.session.commit()

        flash(
            "Mensaje enviado correctamente.",
            "success"
        )

    except Exception:
        db.session.rollback()

        flash(
            "No se pudo enviar el mensaje. Intenta nuevamente.",
            "danger"
        )

    return redirect(
        url_for(
            "mensajeria.ver_conversacion",
            conversacion_id=conversacion.id
        )
    )


# Bandeja de entrada del vendedor
@bp_mensajeria.route(
    "/mis-conversaciones"
)
@login_required
def listar_conversaciones():

    # Verificar que el usuario tenga una tienda
    vendedor_actual = getattr(
        current_user,
        "vendedor",
        None
    )

    if current_user.rol != "vendedor" or vendedor_actual is None:
        abort(403)

    # Consultar únicamente conversaciones de su tienda
    conversaciones = Conversacion.query.filter_by(
        vendedor_id=vendedor_actual.id
    ).order_by(
        Conversacion.fecha_creacion.desc()
    ).all()

    return render_template(
        "mensajeria/listar_conversaciones.html",
        conversaciones=conversaciones
    )
