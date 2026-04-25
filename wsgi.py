import os
from dotenv import load_dotenv

load_dotenv()

from app import create_app

app = create_app('production')

# Ensure upload folder exists
upload_folder = os.path.join(app.root_path, 'static', 'uploads')
os.makedirs(upload_folder, exist_ok=True)

if __name__ == '__main__':
    from waitress import serve
    print("Starting production WSGI server on http://127.0.0.1:5000")
    serve(app, host='127.0.0.1', port=5000, threads=6)
