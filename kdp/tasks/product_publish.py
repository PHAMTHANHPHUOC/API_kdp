import csv
import os
import traceback
from collections import defaultdict
from datetime import datetime, timedelta
from math import nan

import arrow
import gspread
import pandas as pd
from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Sum, FloatField, Q
from django.db.models.functions import Coalesce
from kdp.tasks.book_type import assign_book_types
from newmoon.ggsheet import setup_google_sheet
from oauth2client.service_account import ServiceAccountCredentials

from kdp.filters import KDPProductPublishFilter
from kdp.models import (
    KDPBookType, KDPDownloadSale, KDPNiche, KDPProductPublish, KDPDownloadProductPublish,
    KDPDownloadSaleLog, KDPSale
)
from kdp.tasks.mongo_cache import sync_amazon_product_id_cache, sync_asin_cache
from newmoon.celery import app
from newmoon.firebase import realtime_db
from newmoon.loki import LogLevel, LokiLogger
from newmoon.mongo import get_mongo_database
from newmoon.s3 import upload_to_space
from newmoon.utils import send_csv_export_notification, send_noti_telegram
from newmoon.worker_pool import spin_up_worker_pool


User = get_user_model()
db = get_mongo_database()
asin_cache_col = db['asin_cache']
amazon_product_id_col = db['amazon_product_id_cache']
loki_logger = LokiLogger()
SYSTEM_USERNAME = os.environ.get("SYSTEM_USERNAME")


@app.task(name="scan_product_publish_type", queue="hard")
def scan_product_publish_type():
    try:
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = '1Evc8EAagdCwowaJFSbq8TIV-qlzK_NlJcx7QIpqF6rY'
        sheet_name = 'scan_product_tag'
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()

        products = KDPProductPublish.objects.filter(type__isnull=True)
        for product in products:
            main_title = product.title.split(':')[0]
            for item in records:
                _type = item.get('product_type', None)
                _tag = item.get('product_tag', None)
                _compare = item.get('compare_product', None)
                if _compare:
                    list_compare = str(_compare).split("|")
                    for item_compare in list_compare:
                        if item_compare.lower() in main_title.lower() and item_compare:
                            product.type = _type
                            product.save()
                            break
                else:
                    if _type and not _tag:
                        if str(_type).lower() in main_title.lower():
                            product.type = _type
                            product.save()
                            break
        send_noti_telegram(msg=f"Scan Product Publish Type - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Scan Product Publish - FAILED - {e}")


@app.task(name="remove_duplicate_product_publish", queue="hard")
def remove_duplicate_product_publish():
    send_noti_telegram(msg=f"Remove Duplicate Product Publish - START")
    try:
        for product in KDPProductPublish.objects.values_list('amazon_product_id', flat=True).distinct():
            KDPProductPublish.objects.filter(pk__in=KDPProductPublish.objects.filter(amazon_product_id=product).values_list('id', flat=True)[1:]).delete()
    except:
        send_noti_telegram(msg=f"Remove Duplicate Product Publish - FAILED")
    send_noti_telegram(msg=f"Remove Duplicate Product Publish - COMPLETED")


def read_json_product_task(worker_id, item_id):
    try:
        download_product_publish_obj = KDPDownloadProductPublish.objects.get(id=item_id)
        print(f" Worker {worker_id} - Processing DownloadProductPublish with ID {item_id}")       

        if download_product_publish_obj.publish_json and download_product_publish_obj.status == "pending":
            try:
                print(download_product_publish_obj.publish_json_name)
                df = pd.DataFrame(download_product_publish_obj.publish_json)
                df['LastEditDate'] = pd.to_datetime(df['LastEditDate'], errors='coerce').dt.date
                df['ReleaseDate'] = pd.to_datetime(df['ReleaseDate'], errors='coerce').dt.date
                raw_products = df.replace({nan: None}).to_dict(orient='records')
                if raw_products:
                    for raw_product in raw_products:
                        amazon_product_id_doc = amazon_product_id_col.find_one({"_id": raw_product['ID']})
                        asin_doc = asin_cache_col.find_one({"_id": raw_product['Asin']})
                        if amazon_product_id_doc is not None:
                            pk = amazon_product_id_doc.get('pk')
                            if pk is not None:
                                published_product = KDPProductPublish.objects.filter(pk=pk).first()
                                if published_product:
                                    if raw_product['Status']:
                                        if not str(raw_product['Status']).lower().strip() == str(published_product.status).lower().strip():
                                            published_product.status = raw_product['Status'].capitalize().strip()
                                    if raw_product['Price']:
                                        if not float(raw_product['Price']) == published_product.price:
                                            published_product.price = raw_product['Price']
                                    if not published_product.last_edit_date:
                                        if raw_product['LastEditDate']:
                                            published_product.last_edit_date = raw_product['LastEditDate']
                                        elif raw_product['ReleaseDate']:
                                            published_product.last_edit_date = raw_product['ReleaseDate'] - timedelta(days=1)
                                    if raw_product['ReleaseDate']:
                                        if not raw_product['ReleaseDate'] == published_product.release_date:
                                            published_product.release_date = raw_product['ReleaseDate']

                                    if not raw_product['Title'] == published_product.title:
                                        published_product.title = raw_product['Title']

                                    if not published_product.asin:
                                        if raw_product['Asin']:
                                            published_product.asin = raw_product['Asin']
                                            
                                    if published_product.asin:
                                        published_product.publish_date = published_product.last_edit_date
                                        
                                    published_product.save()
                                    
                        elif asin_doc is not None:
                            pk = asin_doc.get('pk')
                            if pk is not None:
                                published_product = KDPProductPublish.objects.filter(pk=pk).first()
                                
                                if raw_product['Status']:
                                    if not str(raw_product['Status']).lower().strip() == str(published_product.status).lower().strip():
                                        published_product.status = raw_product['Status'].capitalize().strip()
                                        
                                if raw_product['Price']:
                                    if not float(raw_product['Price']) == published_product.price:
                                        published_product.price = raw_product['Price']
                                        
                                if not published_product.last_edit_date:
                                    if raw_product['LastEditDate']:
                                        published_product.last_edit_date = raw_product['LastEditDate']
                                    elif raw_product['ReleaseDate']:
                                        published_product.last_edit_date = raw_product['ReleaseDate'] - timedelta(days=1)
                                    
                                if raw_product['ReleaseDate']:
                                    if not raw_product['ReleaseDate'] == published_product.release_date:
                                        published_product.release_date = raw_product['ReleaseDate']

                                if not raw_product['Title'] == published_product.title:
                                    published_product.title = raw_product['Title']

                                if not published_product.amazon_product_id:
                                    if raw_product['ID']:
                                        published_product.amazon_product_id = raw_product['ID']
                                        
                                if published_product.asin:
                                    published_product.publish_date = published_product.last_edit_date
 
                                published_product.save()
                            
                        else:
                            title = raw_product['Title']
                            amazon_product_id = raw_product['ID']
                            author = raw_product['Author']
                            format_book = raw_product['Format']
                            status = str(raw_product['Status']).capitalize().strip()
                            last_edit_date = raw_product['LastEditDate']
                            release_date = raw_product['ReleaseDate']
                            try:
                                price = float(raw_product['Price'])
                            except:
                                price = 0
                            currency = raw_product['Currency']
                            asin = raw_product['Asin']
                            publish_date = last_edit_date if asin else None

                            if not last_edit_date:
                                if release_date:
                                    last_edit_date = raw_product['ReleaseDate'] - timedelta(days=1)

                            new_published_product = KDPProductPublish.objects.create(
                                title=title,
                                amazon_product_id=amazon_product_id,
                                author=author,
                                format_book=format_book,
                                last_edit_date=last_edit_date,
                                release_date=release_date,
                                price=price,
                                currency=currency,
                                asin=asin,
                                publish_date=publish_date,
                                kdp_account=download_product_publish_obj.kdp_account
                            )

                            if status:
                                new_published_product.status = status
                                new_published_product.save()
                            
                            if asin:
                                asin_cache_col.insert_one({
                                    "_id": asin,
                                    "pk": new_published_product.pk
                                })

                            if amazon_product_id:
                                amazon_product_id_col.insert_one({
                                    "_id": amazon_product_id,
                                    "pk": new_published_product.pk
                                })

                print(f"Worker {worker_id}: Analyzing Product {item_id} - COMPLETED")
                download_product_publish_obj.status = "analyzed"
                download_product_publish_obj.save()
                log_message = f"AccountID: {download_product_publish_obj.kdp_account.pk} | Analyze Product JSON: COMPLETED"
                tags = {
                    "level": LogLevel.INFO.value,
                    "username": download_product_publish_obj.kdp_account.username,
                }
                # loki_logger.push(log_message=log_message, tags=tags)

            except Exception as e:
                print(download_product_publish_obj.publish_csv_name, traceback.format_exc())
                KDPDownloadSaleLog.objects.create(
                    kdp_account=download_product_publish_obj.kdp_account,
                    log=str(traceback.format_exc()),
                    type="analyze"
                )
                # send_noti_telegram(msg=f"Worker {worker_id}: Analyzing Product {item_id} - FAILED - Check Auto Log")
                print(f"Worker {worker_id}: Analyzing Product {item_id} - FAILED - Check Auto Log")
                log_message = f"AccountID: {download_product_publish_obj.kdp_account.pk} | Analyze Product JSON: ERROR"
                tags = {
                    "level": LogLevel.ERROR.value,
                    "username": download_product_publish_obj.kdp_account.username,
                }
                # loki_logger.push(log_message=log_message, tags=tags)

        else:
            if download_product_publish_obj.status == "pending":
                download_product_publish_obj.status = "analyzed"
                download_product_publish_obj.save()
                print(f"Worker {worker_id}: Analyzing Product {item_id} - COMPLETED")
                log_message = f"AccountID: {download_product_publish_obj.kdp_account.pk} | Analyze Product JSON: COMPLETED"
                tags = {
                    "level": LogLevel.ERROR.value,
                    "username": download_product_publish_obj.kdp_account.username,
                }
                # loki_logger.push(log_message=log_message, tags=tags)

    except Exception as e:
        print(f"Worker {worker_id}: Analyzing JSON Product - FAILED - {e}")
        log_message = f"AccountID: {download_product_publish_obj.kdp_account.pk} | Analyze Product JSON: ERROR"
        tags = {
            "level": LogLevel.ERROR.value,
            "username": download_product_publish_obj.kdp_account.username,
        }
        # loki_logger.push(log_message=log_message, tags=tags)


@app.task(name="read_json_product", queue="hard")
def read_json_product():
    if realtime_db.child('read_json_product').get() == True:
        return

    realtime_db.child('read_json_product').set(True)

    tags = {
        "level": LogLevel.INFO.value,
        "username": SYSTEM_USERNAME,
    }

    total_pending_objects_before = KDPDownloadProductPublish.objects.filter(status="pending").count()
    total_objects_before = KDPDownloadProductPublish.objects.count()
    # send_noti_telegram(msg=f"Analyzing JSON Product - START - Total products BEFORE is {total_pending_objects_before}/{total_objects_before} products")
    log_message = f"Total Raw Products Before Analyzing: {total_pending_objects_before}"
    # loki_logger.push(log_message=log_message, tags=tags)

    filters = {"status": "pending"}
    spin_up_worker_pool(KDPDownloadProductPublish, read_json_product_task, filters)

    total_pending_objects_after = KDPDownloadProductPublish.objects.filter(status="pending").count()
    total_objects_after = KDPDownloadProductPublish.objects.count()
    # send_noti_telegram(msg=f"Analyzing JSON Product - COMPLETED - Total products AFTER is {total_pending_objects_after}/{total_objects_after} products")
    log_message = f"Total Raw Products After Analyzing: {total_pending_objects_after}"
    # loki_logger.push(log_message=log_message, tags=tags)

    # Sync Product Publish Cache
    sync_asin_cache.delay()
    sync_amazon_product_id_cache.delay()

    # Assign Book Types
    assign_book_types.delay()

    realtime_db.child('read_json_product').set(False)


@app.task(name="check_pending_records_task", queue="hard")
def check_pending_records_task():
    try:
        pending_products = KDPDownloadProductPublish.objects.filter(status="pending")
        send_noti_telegram(msg=f"Pending Download Product Publish: {pending_products.count()} products")

        pending_sales = KDPDownloadSale.objects.filter(status="pending")
        send_noti_telegram(msg=f"Pending Download Sales: {pending_sales.count()} sales")
    except Exception as e:
        send_noti_telegram(msg=f"Check Pending Records - FAILED - {e}")


@app.task(bind=True, name="kdp_products_products_export_csv_task", queue="hard")
def kdp_products_products_export_csv_task(self, request_user_id, data):
    try:
        request_user = User.objects.get(id=request_user_id)
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Products|Products|Export CSV' - START")

        # Fetch all products
        qs = KDPProductPublish.objects.order_by("-created_at").select_related(
            'kdp_account', 'kdp_account__team'
        ).all()

        _filter = KDPProductPublishFilter(data=data, queryset=qs)

        # Fetch all relevant sales data
        sales_data = KDPSale.objects.filter(
            kdp_product_publish__in=_filter.qs
        ).values(
            'kdp_product_publish', 'marketplace'
        ).annotate(
            total_units=Coalesce(Sum('units_sold'), 0),
            total_royalty=Coalesce(Sum('royalty'), 0.0, output_field=FloatField())
        )

        # Organize sales data by product
        sales_by_product = defaultdict(list)
        for sale in sales_data:
            sales_by_product[sale['kdp_product_publish']].append(sale)

        request_username = request_user.username.split("@")[0]
        filename = f"{request_username}_kdp_products_products_export_csv_{datetime.now().timestamp()}.csv"

        column = [
            "PUBLISH DATE",
            "MODIFIED ON",
            "SUBMITTED ON",
            "TITLE",
            "ASIN",
            "ISBN",
            "BOOK TYPE",
            "STATUS",
            "IMAGE URL",
            "BOOK FORMAT",
            "AUTHOR",
            "PRICE",
            "CURRENCY",
            "ACCOUNT ID",
            "KDP ACCOUNT",
            "ACCOUNT STATUS",
            "TOTAL UNITS SOLD",
            "TOTAL ROYALTY",
            "MARKETPLACE",
        ]

        with open(filename, "w", newline="") as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=column)
            writer.writeheader()

            for item in _filter.qs.iterator(chunk_size=100):
                account_id = item.kdp_account.id if item.kdp_account else ""
                account_username = item.kdp_account.username if item.kdp_account else ""
                account_status = item.kdp_account.status if item.kdp_account else ""
                publish_date = arrow.get(item.publish_date).format("YYYY-MM-DD") if item.publish_date else ""
                last_edit_date = arrow.get(item.last_edit_date).format("YYYY-MM-DD") if item.last_edit_date else ""
                release_date = arrow.get(item.release_date).format("YYYY-MM-DD") if item.release_date else ""

                # Process marketplace data
                marketplace_strings = []
                for sale in sales_by_product.get(item.id, []):
                    marketplace = sale['marketplace']
                    units = sale['total_units']
                    royalty = sale['total_royalty']
                    marketplace_string = f"{marketplace}: US: {units} - Rty: ${royalty:.2f}"
                    marketplace_strings.append(marketplace_string)
                marketplace_data = "\n".join(marketplace_strings)

                row_dict = {
                    "PUBLISH DATE": publish_date,
                    "MODIFIED ON": last_edit_date,
                    "SUBMITTED ON": release_date,
                    "TITLE": item.title,
                    "ASIN": item.asin,
                    "ISBN": f"'{item.isbn}",
                    "BOOK TYPE": item.book_type,
                    "STATUS": item.status,
                    "IMAGE URL": item.image_url,
                    "BOOK FORMAT": item.format_book,
                    "AUTHOR": item.author,
                    "CURRENCY": item.currency,
                    "PRICE": item.price,
                    "ACCOUNT ID": account_id,
                    "KDP ACCOUNT": account_username,
                    "ACCOUNT STATUS": account_status,
                    "TOTAL UNITS SOLD": item.total_units_sold,
                    "TOTAL ROYALTY": item.total_royalty,
                    "MARKETPLACE": marketplace_data,
                }
                writer.writerow(row_dict)

        path = upload_to_space(filename)

        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Products|Products|Export CSV' - COMPLETED")
        send_csv_export_notification(msg=f"Link Download: {path}")
        os.remove(filename)

    except Exception as e:
        send_csv_export_notification(msg=f"Upload '{request_user.username}|KDP Products|Products|Export CSV' - ERROR: {e}")
        os.remove(filename)


def create_code_to_email_mapping(worksheet, headers):
    mapping = {}
    all_values = worksheet.get_all_values()
    code_header = "CODE"
    email_header = "EMAIL"

    code_col = headers.get(code_header)
    email_col = headers.get(email_header)

    if code_col is None or email_col is None:
        raise ValueError(
            f"'{code_header}' or '{email_header}' column not found in the sheet"
        )

    for row in all_values[1:]:
        code = row[code_col]
        email = row[email_col]
        if code and email:
            mapping[code] = email

    return mapping


def get_users_from_user_part(user_part, mapping):
    if not user_part:
        return []

    parts = user_part.split("-")
    users = [mapping.get(part, "") for part in parts]
    return [user for user in users if user]


@app.task(bind=True, name="import_product_info_task", queue="hard")
def import_product_info_task(self, data):
    try:
        send_noti_telegram(msg=f"Import Product Info - START")

        employee_sheet_id = data.get("employee_sheet_id")
        employee_sheet_name = data.get("employee_sheet_name")
        employee_worksheet, employee_headers = setup_google_sheet(
            sheet_id=employee_sheet_id, sheet_name=employee_sheet_name
        )
        mapping = create_code_to_email_mapping(employee_worksheet, employee_headers)

        product_info_sheet_id = data.get("product_info_sheet_id")
        product_info_sheet_names = [
            name.strip() for name in data.get("product_info_sheet_names").split(",")
        ]

        products_count = 0

        for product_info_sheet_name in product_info_sheet_names:
            try:
                product_worksheet, product_headers = setup_google_sheet(
                    sheet_id=product_info_sheet_id, sheet_name=product_info_sheet_name
                )
                all_rows = product_worksheet.get_all_values()
                for row_index, row in enumerate(all_rows[1:], start=1):
                    try:
                        if not row[product_headers["CODE ASIN"]]:
                            continue

                        product_code_parts = row[product_headers["CODE ASIN"]].split(".")

                        if len(product_code_parts) < 3:
                            send_noti_telegram(
                                msg=f"Skipping sheet id '{product_info_sheet_id}', sheet name '{product_info_sheet_name}', row '{row_index}': Invalid CODE ASIN format"
                            )
                            continue

                        book_type_code = product_code_parts[0]
                        users_part = product_code_parts[1]

                        niche_subniche_part = product_code_parts[2].split("-")
                        niche_part = niche_subniche_part[0]
                        subniche_part = (
                            niche_subniche_part[1]
                            if len(niche_subniche_part) > 1
                            else niche_part
                        )

                        users = get_users_from_user_part(users_part, mapping)

                        book_type = KDPBookType.objects.filter(code=book_type_code).first()
                        related_users = User.objects.filter(username__in=users)
                        if niche_part and subniche_part:
                            niche, _ = KDPNiche.objects.get_or_create(
                                niche=niche_part,
                                sub_niche=subniche_part,
                                defaults={"niche": niche_part, "sub_niche": subniche_part},
                            )
                        else:
                            niche = None

                        asins = [
                            row[product_headers[f"ASIN {i}"]]
                            for i in range(1, 6)
                            if row[product_headers[f"ASIN {i}"]]
                        ]

                        isbns = [
                            row[product_headers[f"ISBN {i}"]]
                            for i in range(1, 6)
                            if row[product_headers[f"ISBN {i}"]]
                        ]

                        titles = [
                            row[product_headers[f"TITLE {i}"]]
                            for i in range(1, 6)
                            if row[product_headers[f"TITLE {i}"]]
                        ]
                        title_query = Q()
                        for title in titles:
                            title_query |= Q(title__icontains=title)

                        products = KDPProductPublish.objects.filter(
                            Q(asin__in=asins) | Q(isbn__in=isbns) | title_query
                        )
                        if products.exists():
                            for product in products:
                                product.book_type = book_type
                                product.niche = niche
                                product.save()

                                existing_users = set(product.related_users.all())
                                new_users = set(related_users) - existing_users
                                product.related_users.add(*new_users)
                                products_count += 1

                    except Exception as e:
                        send_noti_telegram(
                            msg=f"Error processing sheet id '{product_info_sheet_id}', sheet name '{product_info_sheet_name}', row '{row_index}': {e}"
                        )
                        continue

            except Exception as e:
                send_noti_telegram(msg=f"Error processing sheet '{product_info_sheet_name}': {e}")
                continue

        send_noti_telegram(msg=f"Import Product Info - COMPLETED - {products_count} products updated from sheet id '{product_info_sheet_id}' and sheet names '{product_info_sheet_names}'")

    except Exception as e:
        send_noti_telegram(msg=f"Import Product Info - FAILED - {e}")
