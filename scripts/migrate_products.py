from django.db import transaction
from kdp.models import KDPProduct, KDPProductPublish
from newmoon.worker_pool import spin_up_worker_pool


@transaction.atomic
def migrate_kdp_products():
    # Fields to update or create
    fields_to_migrate = [
        'title', 'author', 'asin', 'isbn', 'image_url', 'kdp_account',
        'type', 'total_units_sold', 'total_royalty', 'ages',
        'trademark_level', 'idea'
    ]

    # Fields that require special handling
    m2m_fields = ['tags', 'related_users']

    def migrate_product(worker_id, product_id):
        product = KDPProduct.objects.get(id=product_id)
        if product.asin:
            publish_products = KDPProductPublish.objects.filter(asin=product.asin)
            if publish_products.exists():
                publish_product = publish_products.first()
            else:
                publish_product = KDPProductPublish(asin=product.asin)
        else:
            publish_product = KDPProductPublish()

        # Update fields
        for field in fields_to_migrate:
            if hasattr(product, field):
                setattr(publish_product, field, getattr(product, field))

        if publish_product.last_edit_date:
            publish_product.publish_date = publish_product.last_edit_date
        else:
            publish_product.publish_date = product.publish_date
        
        # Save the product
        publish_product.save()

        # Handle many-to-many relationships
        for field in m2m_fields:
            if hasattr(product, field):
                getattr(publish_product, field).set(getattr(product, field).all())

        print(f"Worker {worker_id}: Migrated product {product_id} with ASIN: {product.asin}")

    spin_up_worker_pool(KDPProduct, migrate_product, {}, max_num_workers=4)
    print("Migration completed.")

def run():
    # Run the migration
    migrate_kdp_products()