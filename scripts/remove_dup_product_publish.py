from django.db.models import Count

from kdp.models import KDPProductPublish


def run():
    for product in KDPProductPublish.objects.values_list('amazon_product_id', flat=True).distinct():
        KDPProductPublish.objects.filter(pk__in=KDPProductPublish.objects.filter(amazon_product_id=product).values_list('id', flat=True)[1:]).delete()
    print('Finished!!!')
