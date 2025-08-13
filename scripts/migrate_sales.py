from django.db import transaction
from kdp.models import KDPSale, KDPProductPublish
from newmoon.worker_pool import spin_up_worker_pool

def migrate_kdp_sales():
    updated_count = 0
    skipped_count = 0

    def migrate_sale(worker_id, sale_id):
        nonlocal updated_count, skipped_count

        with transaction.atomic():
            sale = KDPSale.objects.select_for_update().get(id=sale_id)
            product = sale.kdp_product
            if product and product.asin:
                try:
                    product_publish = KDPProductPublish.objects.filter(asin=product.asin).first()
                    if product_publish:
                        sale.kdp_product_publish = product_publish
                        sale.save()
                        updated_count += 1
                        print(f"Worker {worker_id}: {sale.pk}. Updated sale {sale.order_number} to product publish {product_publish.asin}")
                    else:
                        skipped_count += 1
                        print(f"Worker {worker_id}: {sale.pk}. Skipped sale {sale.order_number}. No matching KDPProductPublish found for ASIN {product.asin}")
                except KDPProductPublish.DoesNotExist:
                    skipped_count += 1
                    print(f"Worker {worker_id}: {sale.pk}. Skipped sale {sale.order_number}. No matching KDPProductPublish found for ASIN {product.asin}")
            else:
                skipped_count += 1
                print(f"Worker {worker_id}: {sale.pk}. Skipped sale {sale.order_number}. No ASIN found for associated product.")

    filters = {
        'kdp_product__isnull': False,
        'kdp_product_publish__isnull': True
    }

    spin_up_worker_pool(KDPSale, migrate_sale, filters, max_num_workers=4)

    total_sales = KDPSale.objects.filter(**filters).count()
    print(f"\nMigration completed.")
    print(f"Total sales processed: {total_sales}")
    print(f"Sales updated: {updated_count}")
    print(f"Sales skipped: {skipped_count}")

def run():
    migrate_kdp_sales()