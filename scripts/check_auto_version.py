from django.db.models import Count 
from kdp.models import KDPAccount


def run():
    auto_version_counts = KDPAccount.objects.values('auto_version').annotate(count=Count('auto_version')) 
    for auto_version in auto_version_counts:
        print(f"Auto version: {auto_version['auto_version']}, Count: {auto_version['count']}")
        