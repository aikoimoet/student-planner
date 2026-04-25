import os
from flask import Flask
from app.config import config
from app.extensions import db, login_manager, migrate
from app.models import User


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'development')

    app = Flask(__name__, template_folder='../templates', static_folder='../static')
    app.config.from_object(config.get(config_name, config['default']))

    # Ensure upload folder exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    # Ensure instance folder exists for SQLite database
    db_path = app.config['SQLALCHEMY_DATABASE_URI'].replace('sqlite:///', '')
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    # Register blueprints
    from app.blueprints.auth import bp as auth_bp
    app.register_blueprint(auth_bp)

    from app.blueprints.main import bp as main_bp
    app.register_blueprint(main_bp)

    from app.blueprints.tasks import bp as tasks_bp
    app.register_blueprint(tasks_bp)

    from app.blueprints.study import bp as study_bp
    app.register_blueprint(study_bp)

    from app.blueprints.grades import bp as grades_bp
    app.register_blueprint(grades_bp)

    from app.blueprints.calendar import bp as calendar_bp
    app.register_blueprint(calendar_bp)

    from app.blueprints.friends import bp as friends_bp
    app.register_blueprint(friends_bp)

    from app.blueprints.profile import bp as profile_bp
    app.register_blueprint(profile_bp)

    from app.blueprints.admin import bp as admin_bp
    app.register_blueprint(admin_bp)

    from app.blueprints.leaderboard import bp as leaderboard_bp
    app.register_blueprint(leaderboard_bp)

    # Initialize achievements on startup
    with app.app_context():
        from app.utils.helpers import init_achievements, migrate_db
        db.create_all()
        init_achievements()
        migrate_db()

    return app

