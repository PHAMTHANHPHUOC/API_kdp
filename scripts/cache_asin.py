from kdp.models import KDPProductPublish
from newmoon.mongo import get_mongo_database


def run():
    db = get_mongo_database()
    collection = db['asin_cache']
    print("BEGIN CACHING ASIN -----")
    products = KDPProductPublish.objects.filter(asin__isnull=False).exclude(asin="")
    count = 1
    for product in products:
        existing_doc = collection.find_one({'_id': product.asin})
        if existing_doc is None:
            doc_to_insert = {
                "_id": product.asin,
                "pk": product.pk
            }
            inserted_doc = collection.insert_one(doc_to_insert)
            
            print(f"{count}. _id: {inserted_doc.inserted_id}")
            
            count += 1
    print("FINISHED CACHING ASIN !!!")