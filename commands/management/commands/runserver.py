from django.contrib.staticfiles.management.commands.runserver import Command as StaticFilesRunserverCommand
from newmoon.firebase import realtime_db


class Command(StaticFilesRunserverCommand):
    def inner_run(self, *args, **options):
        # Call your additional function here
        self.reset_firebase_task_status()

        # Call the original inner_run method
        super().inner_run(*args, **options)

    def reset_firebase_task_status(self):
        realtime_db.child('read_json_product').set(False)
        realtime_db.child('read_json_sale').set(False)