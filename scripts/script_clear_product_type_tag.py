from kdp.models import KDPProduct


def run():
    try:
        # Clear Product Type
        list_product = KDPProduct.objects.all().update(type=None)

        # Clear Product Tag
        for product in KDPProduct.objects.filter(tags__isnull=False):
            if product.tags:
                product.tags.clear()
        print("FINISH!!!")
    except Exception as e:
        print(f"FAILED!! - {e}")
