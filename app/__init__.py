from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from celery import Celery
import redis
from config import config

db = SQLAlchemy()

def make_celery(app):
    celery = Celery(
        app.import_name,
        backend=app.config['CELERY_RESULT_BACKEND'],
        broker=app.config['CELERY_BROKER_URL']
    )
    celery.conf.update(app.config)
    
    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)
    
    celery.Task = ContextTask
    return celery

def create_app(config_name='default'):
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize Redis
    app.redis = redis.Redis(
        host=app.config['REDIS_HOST'],
        port=app.config['REDIS_PORT'],
        db=app.config['REDIS_DB']
    )
    
    # Register blueprints
    from app.api.scanner import scanner_bp
    from app.api.reports import reports_bp
    from app.api.integrations import integrations_bp
    
    app.register_blueprint(scanner_bp, url_prefix='/api/scanner')
    app.register_blueprint(reports_bp, url_prefix='/api/reports')
    app.register_blueprint(integrations_bp, url_prefix='/api/integrations')
    
    return app