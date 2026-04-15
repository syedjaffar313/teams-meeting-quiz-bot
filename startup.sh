gunicorn function_app:app --bind 0.0.0.0:8000 --worker-class aiohttp.GunicornWebWorker --workers 1
