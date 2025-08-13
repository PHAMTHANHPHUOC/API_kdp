import traceback
from kdp.models import KDPDownloadSaleLog


def run():
    for obj_log in KDPDownloadSaleLog.objects.all().order_by('id'):
        if "Stacktrace" in obj_log.log:
            obj_log.log = obj_log.log.split("Stacktrace")[0]
            obj_log.save()
    print("FINISHED!")
