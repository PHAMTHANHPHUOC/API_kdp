from kdp.models import KDPProductPublish
from newmoon.mongo import get_mongo_database


def run():
    db = get_mongo_database()
    collection = db['amazon_product_id_cache']
    print("BEGIN CACHING Amazon Product ID -----")
    published_products = KDPProductPublish.objects.filter(amazon_product_id__isnull=False).exclude(amazon_product_id="")
    count = 1
    for product in published_products:
        existing_doc = collection.find_one({'_id': product.amazon_product_id})
        if existing_doc is None:
            doc_to_insert = {
                "_id": product.amazon_product_id,
                "pk": product.pk
            }
            inserted_doc = collection.insert_one(doc_to_insert)
            
            print(f"{count}. _id: {inserted_doc.inserted_id}")
            
            count += 1
    print("FINISHED CACHING Amazon Product ID !!!")