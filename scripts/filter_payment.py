import datetime

from django.db.models import Count

from kdp.models import KDPPayment, KDPProductPublish


def run():
    account_resolved = KDPPayment.objects.all().filter(status='Resolved').distinct().values_list('kdp_account_id')
    account_publish = KDPProductPublish.objects.filter(status='Block').distinct().values_list('kdp_account_id')
    account_no_resolved = KDPPayment.objects.all().exclude(kdp_account__id__in=account_resolved)\
        .exclude(kdp_account__id__in=account_publish)\
        .filter(kdp_account__status='active', payment_date__lte=datetime.date(2022, 1, 1))\
        .values('kdp_account__username')\
        .distinct()
    if account_no_resolved:
        for _obj in account_no_resolved:
            print(_obj['kdp_account__username'])
    else:
        print("Empty Account")

