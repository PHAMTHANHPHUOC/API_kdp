from newmoon.firebase import realtime_db


# Define the reset function
def reset_firebase_task_status():
    realtime_db.child('read_json_product').set(False)
    realtime_db.child('read_json_sale').set(False)

# Hook for Gunicorn
def on_starting(server):
    reset_firebase_task_status()

# Other Gunicorn configuration settings
bind = '0.0.0.0:5001'
workers = 2
worker_class = 'uvicorn.workers.UvicornWorker'