from kdp.models import KDPProductPublish
from newmoon.celery import app
from newmoon.mongo import get_mongo_database
from newmoon.utils import send_noti_telegram


@app.task(name="sync_asin_cache", queue="hard")
def sync_asin_cache():
    try: 
        # send_noti_telegram("Sync MongoDB ASIN Cache - START")
        db = get_mongo_database()
        collection = db['asin_cache']
        
        products = KDPProductPublish.objects.filter(asin__isnull=False).exclude(asin="")
        count = 1
        for product in products:
            existing_doc = collection.find_one({'_id': product.asin})
            if existing_doc is None:
                doc_to_insert = {
                    "_id": product.asin,
                    "pk": product.pk
                }
                collection.insert_one(doc_to_insert)
                
                count += 1
        # send_noti_telegram(f"Sync MongoDB ASIN with {count - 1} caches - FINISHED")
        
    except Exception as e:
        print(e)
        # send_noti_telegram(msg=f"Sync MongoDB ASIN Cache - FAILED - {e}")
    
    
@app.task(name="sync_amazon_product_id_cache", queue="hard")
def sync_amazon_product_id_cache():
    try:
        # send_noti_telegram("Sync MongoDB Amazon Product ID Cache - START")
        db = get_mongo_database()
        collection = db['amazon_product_id_cache']
        products = KDPProductPublish.objects.filter(amazon_product_id__isnull=False).exclude(amazon_product_id="")
        count = 1
        for product in products:
            existing_doc = collection.find_one({'_id': product.amazon_product_id})
            if existing_doc is None:
                doc_to_insert = {
                    "_id": product.amazon_product_id,
                    "pk": product.pk
                }
                collection.insert_one(doc_to_insert)
                
                count += 1
        # send_noti_telegram(f"Sync MongoDB Amazon Product ID with {count - 1} caches - FINISHED")
        
    except Exception as e:
        print(e)
        # send_noti_telegram(msg=f"Sync MongoDB Amazon Product ID Cache - FAILED - {e}")