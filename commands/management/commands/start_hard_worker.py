from subprocess import Popen
from django.core.management.base import BaseCommand
from newmoon.firebase import realtime_db


class Command(BaseCommand):
    help = 'Starts a hard Celery worker with additional hooks.'

    def handle(self, *args, **options):
        # Execute some additional code before starting the worker
        self.reset_firebase_task_status()
        
        # Start Hard Celery worker using subprocess
        command = [
            'celery', '-A', 'newmoon', 'worker',
            '--loglevel=INFO',
            '--queues=celery,hard',
            '--purge'
        ]
        process = Popen(command)
        process.wait()
        
    def reset_firebase_task_status(self):
        realtime_db.child('read_json_product').set(False)
        realtime_db.child('read_json_sale').set(False)