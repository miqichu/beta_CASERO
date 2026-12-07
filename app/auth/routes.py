import re
import unicodedata

from flask import (
    render_template,
    request,
    redirect,
    url_for,
    flash
)

from flask_login import (
    login_user,
    logout_user,
    current_user
)

from sqlalchemy.exc import IntegrityError

from app.auth import bp_auth
from app.extensions import db, bcrypt
from app.models import Usuario, Vendedor


def crear_slug(nombre):
    texto = unicodedata.normalize("NFKD", nombre)
    texto = texto.encode("ascii", "ignore").decode("ascii")
    texto = texto.lower().strip()
    texto = re.sub(r"[^a-z0-9]+", "-", texto)
    return texto.strip("-")


@bp_auth.route("/registro", methods=["GET", "POST"])
def registro():

    if current_user.is_authenticated:
        return redirect(url_for("index"))

    if request.method == "POST":

        nombre = request.form.get("nombre", "").strip()
        correo = request.form.get("correo", "").strip().lower()
        telefono = request.form.get("telefono", "").strip()

        password = request.form.get("password", "")
        confirmar = request.form.get("confirmar", "")

        rol = request.form.get("rol", "cliente")

        nombre_tienda = request.form.get(
            "nombre_tienda", ""
        ).strip()

        # Validaciones
        if not nombre or not correo or not password:
            flash("Completa los campos obligatorios.", "danger")
            return redirect(url_for("auth.registro"))

        if rol not in ["cliente", "vendedor"]:
            flash("El tipo de cuenta seleccionado no es válido.", "danger")
            return redirect(url_for("auth.registro"))

        if password != confirmar:
            flash("Las contraseñas no coinciden.", "danger")
            return redirect(url_for("auth.registro"))

        if len(password) < 8:
            flash("La contraseña debe tener al menos 8 caracteres.", "danger")
            return redirect(url_for("auth.registro"))

        if rol == "vendedor" and not nombre_tienda:
            flash("Debes introducir el nombre de tu tienda.", "danger")
            return redirect(url_for("auth.registro"))

        if Usuario.query.filter_by(correo=correo).first():
            flash("Este correo ya está registrado.", "warning")
            return redirect(url_for("auth.registro"))

        # Cifrar contraseña
        password_hash = bcrypt.generate_password_hash(
            password
        ).decode("utf-8")

        usuario = Usuario(
            nombre=nombre,
            correo=correo,
            telefono=telefono,
            password_hash=password_hash,
            rol=rol
        )

        try:

            db.session.add(usuario)
            db.session.flush()

            # Si es vendedor, crear su tienda
            if rol == "vendedor":

                slug_base = crear_slug(nombre_tienda) or "tienda"
                slug = slug_base
                contador = 1

                while Vendedor.query.filter_by(slug=slug).first():
                    slug = f"{slug_base}-{contador}"
                    contador += 1

                vendedor = Vendedor(
                    usuario_id=usuario.id,
                    nombre_tienda=nombre_tienda,
                    slug=slug
                )

                db.session.add(vendedor)

            db.session.commit()

            flash(
                "Cuenta creada correctamente. Ahora puedes iniciar sesión.",
                "success"
            )

            return redirect(url_for("auth.login"))

        except IntegrityError:

            db.session.rollback()

            flash(
                "No se pudo registrar la cuenta. Comprueba los datos.",
                "danger"
            )

    return render_template("auth/registro.html")


@bp_auth.route("/login", methods=["GET", "POST"])
@bp_auth.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        if current_user.rol == "vendedor":
            return redirect(url_for("vendedores.panel"))

        return redirect(url_for("index"))

    if request.method == "POST":

        correo = request.form.get(
            "correo", ""
        ).strip().lower()

        password = request.form.get("password", "")

        usuario = Usuario.query.filter_by(
            correo=correo
        ).first()

        if usuario and usuario.estado and bcrypt.check_password_hash(
            usuario.password_hash,
            password
        ):

            login_user(usuario)

            flash("Bienvenido a CASERO.", "success")

            destino = request.args.get("next")

            if destino and destino.startswith("/") and not destino.startswith("//"):
                return redirect(destino)

            if usuario.rol == "vendedor":
                return redirect(url_for("vendedores.panel"))

            return redirect(url_for("index"))

        flash(
            "Correo o contraseña incorrectos, o cuenta inactiva.",
            "danger"
        )

    return render_template("auth/login.html")


@bp_auth.route("/logout")
def logout():

    logout_user()

    flash("Has cerrado sesión correctamente.", "info")

    return redirect(url_for("index"))