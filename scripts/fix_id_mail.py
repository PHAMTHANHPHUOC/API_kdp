import hashlib

from kdp.models import KDPEmail


def run():
    obj_email = KDPEmail.objects.filter(email_id__isnull=True)
    if obj_email:
        for item in KDPEmail.objects.filter(email_id__isnull=True):
            raw_id = f"{item.date.strftime('%m%d%Y%H%M%S')}{item.name.strip()}"
            email_id = hashlib.md5(raw_id.encode('utf-8')).hexdigest()
            item.email_id = email_id
            item.save()
        print("Finished !!!")
    else:
        print("Empty email not email id")