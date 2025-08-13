import datetime
import re

from kdp.models import KDPEmail, KDPAccount


def run():
    try:
        obj_email = KDPEmail.objects.filter(kdp_account__isnull=True)
        for email in obj_email:
            username_email = email.name
            check_name = re.search(r'<(.*?)>', str(username_email))
            if check_name:
                username_email = check_name.group(1).lower()
                email.name = username_email

            kdp_account = KDPAccount.objects.filter(username=username_email).first()
            if kdp_account:
                email.kdp_account = kdp_account

            email.save()
    except Exception as e:
        print(f"FAILED - {e}")
    print('FINISHED!!!')
