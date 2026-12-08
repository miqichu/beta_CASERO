
from flask import Flask, render_template, request

from app.config import Config
from app.extensions import db, migrate, login_manager, bcrypt

from app.models import (
    Usuario,
    Vendedor,
    Producto,
    Categoria
)

from app.auth import bp_auth
from app.vendedores import bp_vendedores
from app.productos import bp_productos
from app.inventario import bp_inventario
from app.ventas import bp_ventas
from app.mensajeria import bp_mensajeria


def create_app():

    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static"
    )

    app.config.from_object(Config)

    # Inicializar extensiones
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)

    # Configuración de sesiones
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Debes iniciar sesión."
    login_manager.login_message_category = "warning"

    # Cargar usuario
    @login_manager.user_loader
    def cargar_usuario(usuario_id):

        try:
            return db.session.get(
                Usuario,
                int(usuario_id)
            )

        except (ValueError, TypeError):
            return None

    # Registrar módulos
    app.register_blueprint(bp_auth)
    app.register_blueprint(bp_vendedores)
    app.register_blueprint(bp_productos)
    app.register_blueprint(bp_inventario)
    app.register_blueprint(bp_ventas)
    app.register_blueprint(bp_mensajeria)

    # Página principal del comprador
    @app.route("/")
    def index():

        busqueda = request.args.get("q", "").strip()
        categoria_id = request.args.get("categoria", "").strip()

        # Productos publicados
        consulta = Producto.query.filter_by(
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

        # Filtrar por categoría
        if categoria_id:

            try:
                categoria_id_numero = int(categoria_id)

                consulta = consulta.filter(
                    Producto.categoria_id == categoria_id_numero
                )

            except ValueError:
                categoria_id = ""

        productos_destacados = (
            consulta
            .order_by(Producto.fecha_publicacion.desc())
            .limit(12)
            .all()
        )

        # Categorías activas
        categorias = (
            Categoria.query
            .filter_by(estado=True)
            .order_by(Categoria.nombre.asc())
            .all()
        )

        return render_template(
            "index.html",
            productos_destacados=productos_destacados,
            categorias=categorias,
            busqueda=busqueda,
            categoria_seleccionada=categoria_id
        )

    return app
