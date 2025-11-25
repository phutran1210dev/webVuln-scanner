from app import create_app
import os

# Create Flask application
app = create_app(os.environ.get('FLASK_ENV', 'production'))

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)