from newmoon.celery import app

def run():
    inspector = app.control.inspect()
    active_tasks = inspector.active()
    print(active_tasks)
