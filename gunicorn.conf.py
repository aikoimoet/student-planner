# Gunicorn configuration for Linux/Mac deployment
# Usage: gunicorn -c gunicorn.conf.py wsgi:app

bind = "0.0.0.0:5000"
workers = 4
threads = 2
timeout = 120
keepalive = 5
errorlog = "-"
accesslog = "-"
capture_output = True
enable_stdio_inheritance = True

