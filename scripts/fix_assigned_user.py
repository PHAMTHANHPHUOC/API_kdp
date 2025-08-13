import traceback
from kdp.models import KDPAccount
from browser.models import FingerBrowser


def run():
    for obj_kdp in KDPAccount.objects.all().order_by('id'):
        obj_kdp.assigned_users.add(obj_kdp.user)
    for obj_account in FingerBrowser.objects.all().order_by('id'):
        obj_account.assigned_users.add(obj_account.user)
    print(" ***** FINISHED ******")

