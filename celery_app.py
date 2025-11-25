from celery import Celery
import os

def make_celery():
    """Create Celery instance"""
    celery = Celery('webvuln-scanner')
    
    # Configure Celery
    celery.conf.update(
        broker_url=os.environ.get('CELERY_BROKER_URL', 'redis://localhost:6379/0'),
        result_backend=os.environ.get('CELERY_RESULT_BACKEND', 'redis://localhost:6379/0'),
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='UTC',
        enable_utc=True,
    )
    
    return celery

# Create global celery instance
celery = make_celery()

# Import tasks after celery instance is created
from app.tasks import *