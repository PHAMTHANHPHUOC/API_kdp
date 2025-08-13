from kdp.models import KDPAccount


def run():
    for obj_kdp in KDPAccount.objects.all().order_by('id'):
        obj_kdp.bank_number = obj_kdp.bank_number.strip("'").strip()
        obj_kdp.save()
