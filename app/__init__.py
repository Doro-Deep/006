from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from config import Config

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message = '请先登录以访问此页面。'
csrf = CSRFProtect()

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    from app.routes.auth import auth
    from app.routes.student import student
    from app.routes.admin import admin
    
    app.register_blueprint(auth, url_prefix='/auth')
    app.register_blueprint(student, url_prefix='/student')
    app.register_blueprint(admin, url_prefix='/admin')
    
    from app.routes.main import main
    app.register_blueprint(main)
    
    from app.models import User
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    return app
