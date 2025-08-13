import os
import traceback

import arrow
import pandas as pd

from kdp.tasks.monitor import monitor_eoffice_heartbeat
from newmoon.loki import LogLevel, LokiLogger
from kdp.models import (
    KDPDownloadSale,
    KDPDownloadSaleLog,
    KDPPayment,
    KDPProductPublish,
    KDPSale,
)
from kdp.tasks.report_publishing.product_type import chart_product_type_publishing
from kdp.tasks.report_publishing.publishing import chart_publishing
from newmoon.celery import app
from newmoon.firebase import realtime_db
from newmoon.mongo import get_mongo_database
from newmoon.utils import send_noti_telegram
from newmoon.worker_pool import spin_up_worker_pool
from .calculate import (
    cal_total_product_sale,
    check_date_sale_account,
    scan_last_date_order,
)
from .report_kdp import (
    best_selling,
    market,
    account,
    sale_refund_royalty,
    payment,
    top_product,
    sale_all_team,
    general_status_unitsold,
    product_publish,
    product_tags,
    book_type,
)
from .dashboard import cal_payment_all
from .report_personal import report
from .account import account_status_activity


# loki_logger = LokiLogger()
SYSTEM_USERNAME = os.environ.get("SYSTEM_USERNAME")
db = get_mongo_database()
asin_cache_col = db["asin_cache"]


@app.task(name="handle_charts_and_reports", queue="hard")
def handle_charts_and_reports():
    cal_total_product_sale.delay()
    cal_payment_all.delay()
    check_date_sale_account.delay()
    scan_last_date_order.delay()
    account_status_activity.delay()
    payment.chart_payment.delay()
    account.chart_account_status.delay()
    account.chart_account_mail_status.delay()
    account.chart_account_mail_scan_status.delay()
    product_publish.table_new_live_products.delay()
    best_selling.table_best_selling.delay()
    market.chart_market.delay()
    sale_refund_royalty.chart_sale_refund_royalty.delay()
    top_product.table_top_product.delay()
    sale_all_team.chart_sale_all_team.delay()
    general_status_unitsold.chart_general_status_unitsold.delay()
    report.table_report_personal.delay()
    product_tags.chart_product_tags.delay()
    book_type.chart_book_type.delay()
    chart_product_type_publishing.delay()
    chart_publishing.delay()


def read_json_sale_task(worker_id, item_id):
    download_sale_obj = KDPDownloadSale.objects.get(pk=item_id)
    print(f"Worker {worker_id} - Processing DownloadSale with ID {item_id}")

    if download_sale_obj.sale_json:
        handle_sale_json(download_sale_obj)

    if download_sale_obj.payment_json:
        handle_payment_json(download_sale_obj)

    download_sale_obj.status = "analyzed"
    download_sale_obj.save()

    log_message = (
        f"AccountID: {download_sale_obj.kdp_account.pk} | Analyze Sales JSON: COMPLETED"
    )
    tags = {
        "level": LogLevel.INFO.value,
        "username": download_sale_obj.kdp_account.username,
    }
    # loki_logger.push(log_message=log_message, tags=tags)

    print(f"Worker {worker_id}: Analyzing Sale {item_id} - COMPLETED")


@app.task(name="read_json_sale", queue="hard")
def read_json_sale():
    if realtime_db.child("read_json_sale").get() == True:
        return

    realtime_db.child("read_json_sale").set(True)

    tags = {
        "level": LogLevel.INFO.value,
        "username": SYSTEM_USERNAME,
    }
    total_pending_objects_before = KDPDownloadSale.objects.filter(
        status="pending"
    ).count()
    total_objects_before = KDPDownloadSale.objects.count()
    # send_noti_telegram(
    #     msg=f"Analyzing JSON Sale - START - Total sales BEFORE is {total_pending_objects_before}/{total_objects_before} sales"
    # )
    log_message = f"Total Raw Sales Before Analyzing: {total_pending_objects_before}"
    # loki_logger.push(log_message=log_message, tags=tags)

    filters = {"status": "pending"}
    spin_up_worker_pool(KDPDownloadSale, read_json_sale_task, filters)

    total_pending_objects_after = KDPDownloadSale.objects.filter(
        status="pending"
    ).count()
    total_objects_after = KDPDownloadSale.objects.count()
    # send_noti_telegram(
    #     msg=f"Analyzing JSON Sale - COMPLETED - Total sales AFTER is {total_pending_objects_after}/{total_objects_after} sales"
    # )
    # log_message = f"Total Raw Sales After Analyzing: {total_pending_objects_after}"
    # loki_logger.push(log_message=log_message, tags=tags)

    # monitor_eoffice_heartbeat.delay()

    print("Analyzing JSON Sale - OK")
    realtime_db.child("read_json_sale").set(False)


def handle_sale_json(obj_download):
    is_error = False
    try:
        df = pd.DataFrame(obj_download.sale_json)
        df["Royalty"] = df["Royalty"].astype(float)
        df["UnitsSold"] = df["UnitsSold"].astype(int)
        df["UnitsRefunded"] = df["UnitsRefunded"].astype(int)
        df_groupby = df.groupby(["ASIN", "RoyaltyDate", "Marketplace"])[
            ["UnitsSold", "Royalty", "UnitsRefunded"]
        ].sum()
        order_number_cache = dict()
        for item in df_groupby.index:
            order_number_cache["|".join(item)] = {
                "units_sold": int(df_groupby.loc[item, "UnitsSold"]),
                "royalty": float(df_groupby.loc[item, "Royalty"]),
                "units_refunded": int(df_groupby.loc[item, "UnitsRefunded"]),
                "is_save": False,
            }
        for sale in df.to_dict(orient="records"):
            if pd.notnull(sale["OrderDate"]):
                try:
                    asin = sale["ASIN"]
                    isbn = sale["ISBN"]
                    order_date = sale["RoyaltyDate"]
                    title = sale["Title"]
                    author_name = sale["Author"]
                    marketplace = sale["Marketplace"]
                    order_number = f"{asin}|{order_date}|{marketplace}"
                    _cache = order_number_cache.get(order_number, {})
                    if not _cache.get("is_save", False):
                        units_sold = _cache.get("units_sold", 0)
                        units_refunded = _cache.get("units_refunded", 0)
                        royalty = _cache.get("royalty", 0)
                        order_number_cache[order_number]["is_save"] = True
                    else:
                        continue

                    asin_cache_doc = asin_cache_col.find_one({"_id": asin})
                    if asin_cache_doc is not None:
                        pk = asin_cache_doc.get("pk")
                        if pk is not None:
                            obj_product = KDPProductPublish.objects.filter(
                                pk=pk
                            ).first()
                            if obj_product:
                                obj_product.author = author_name
                                obj_product.isbn = isbn
                                obj_product.image_url = f"http://images.amazon.com/images/P/{asin}.01._SCTZZZZZZZ_.jpg"
                                obj_product.publish_date = obj_product.last_edit_date
                                obj_product.save()
                    else:
                        obj_product = KDPProductPublish.objects.create(
                            author=author_name,
                            isbn=isbn,
                            image_url=f"http://images.amazon.com/images/P/{asin}.01._SCTZZZZZZZ_.jpg",
                            title=title,
                            kdp_account=obj_download.kdp_account,
                        )

                        doc_to_insert = {"_id": asin, "pk": obj_product.pk}
                        asin_cache_col.insert_one(doc_to_insert)

                    ordered_at = arrow.get(order_date, "YYYY-MM-DD").date()
                    transaction_type = sale["TransactionType"]
                    listing_price = float(sale["ListingPrice"])
                    offer_price = float(sale["OfferPrice"])
                    manufacturing_cost = float(sale["Manufacturing"])
                    currency = sale["Currency"]
                    obj_kdp_order = KDPSale.objects.filter(
                        order_number__icontains=order_number
                    ).first()
                    if obj_kdp_order:
                        obj_kdp_order.marketplace = marketplace
                        obj_kdp_order.units_sold = units_sold
                        obj_kdp_order.units_refunded = units_refunded
                        obj_kdp_order.listing_price = listing_price
                        obj_kdp_order.offer_price = offer_price
                        obj_kdp_order.manufacturing_cost = manufacturing_cost
                        obj_kdp_order.royalty = royalty
                        obj_kdp_order.save()
                        print(obj_kdp_order, "Save")
                    else:
                        obj_kdp_order = KDPSale.objects.create(
                            kdp_account=obj_download.kdp_account,
                            kdp_product_publish=obj_product,
                            ordered_at=ordered_at,
                            marketplace=marketplace,
                            units_sold=units_sold,
                            units_refunded=units_refunded,
                            transaction_type=transaction_type,
                            listing_price=listing_price,
                            offer_price=offer_price,
                            manufacturing_cost=manufacturing_cost,
                            currency=currency,
                            royalty=royalty,
                            order_number=order_number,
                        )
                        print(obj_kdp_order, "Add new")

                except Exception as err1:
                    print(obj_download.sale_csv.name, traceback.format_exc())
                    KDPDownloadSaleLog.objects.create(
                        kdp_account=obj_download.kdp_account,
                        log=str(traceback.format_exc()),
                        type="analyze",
                    )
                    is_error = True
                    log_message = f"AccountID: {obj_download.kdp_account.pk} | Analyze Sales JSON: ERROR"
                    tags = {
                        "level": LogLevel.ERROR.value,
                        "username": obj_download.kdp_account.username,
                    }
                    # loki_logger.push(log_message=log_message, tags=tags)

    except Exception as error:
        KDPDownloadSaleLog.objects.create(
            kdp_account=obj_download.kdp_account,
            log=f"{obj_download.sale_csv_name} - {str(traceback.format_exc())}",
            type="analyze",
        )
        is_error = True
        log_message = (
            f"AccountID: {obj_download.kdp_account.pk} | Analyze Sales JSON: ERROR"
        )
        tags = {
            "level": LogLevel.ERROR.value,
            "username": obj_download.kdp_account.username,
        }
        # loki_logger.push(log_message=log_message, tags=tags)


def handle_payment_json(obj_download):
    is_error = False
    try:
        print(obj_download.payment_json_name)
        df = pd.DataFrame(obj_download.payment_json)
        for payment in df.to_dict(orient="records"):
            if pd.notnull(payment["PaymentNumber"]):
                try:
                    payment_number = str(payment["PaymentNumber"])
                    marketplace = payment["Marketplace"]
                    sale_period_start = arrow.get(
                        payment["StartDate"], "YYYY-MM-DD"
                    ).date()
                    sale_period_end = arrow.get(payment["EndDate"], "YYYY-MM-DD").date()
                    payment_date = arrow.get(
                        payment["PaymentDate"], "YYYY-MM-DD"
                    ).date()
                    payment_method = payment["PaymentMethod"]
                    currency = payment["Currency"]
                    payout_amount = payment["PayoutAmount"]
                    tax = payment["Tax"]
                    accrued_royalty = float(payment["AccruedRoyalty"])
                    adjustments = float(payment["Adjustments"])
                    net_earnings = float(payment["NetEarnings"])
                    source = payment["Source"]
                    try:
                        fx_rate = float(payment["FxRate"])
                    except:
                        fx_rate = 0.0
                    currency_rate = payment["CurrencyRate"]
                    status = payment["Status"]

                    obj_kdp_payment = KDPPayment.objects.filter(
                        payment_number__icontains=payment_number
                    ).first()
                    if obj_kdp_payment:
                        obj_kdp_payment.sale_period_start = sale_period_start
                        obj_kdp_payment.sale_period_end = sale_period_end
                        obj_kdp_payment.payment_date = payment_date
                        obj_kdp_payment.method = payment_method
                        obj_kdp_payment.currency = currency
                        obj_kdp_payment.tax = tax
                        obj_kdp_payment.accrued_royalty = accrued_royalty
                        obj_kdp_payment.adjustments = adjustments
                        obj_kdp_payment.net_earnings = net_earnings
                        obj_kdp_payment.source = source
                        obj_kdp_payment.fx_rate = fx_rate
                        obj_kdp_payment.currency_rate = currency_rate
                        if obj_kdp_payment.status == "Resolved":
                            pass
                        else:
                            if "pending" in str(payout_amount).lower():
                                obj_kdp_payment.payout_amount = float(net_earnings)
                                obj_kdp_payment.status = "Pending"
                            else:
                                obj_kdp_payment.payout_amount = float(payout_amount)
                                obj_kdp_payment.status = status
                        obj_kdp_payment.save()
                        print(obj_kdp_payment, "Save")
                    else:
                        if "pending" in str(payout_amount).lower():
                            payout_amount = float(net_earnings)
                            status = "Pending"
                        else:
                            payout_amount = float(payout_amount)

                        obj_kdp_payment = KDPPayment.objects.create(
                            kdp_account=obj_download.kdp_account,
                            payment_number=payment_number,
                            marketplace=marketplace,
                            sale_period_start=sale_period_start,
                            sale_period_end=sale_period_end,
                            payment_date=payment_date,
                            method=payment_method,
                            currency=currency,
                            tax=tax,
                            accrued_royalty=accrued_royalty,
                            adjustments=adjustments,
                            net_earnings=net_earnings,
                            source=source,
                            fx_rate=fx_rate,
                            currency_rate=currency_rate,
                            payout_amount=payout_amount,
                            status=status,
                        )
                        print(obj_kdp_payment, "Add new")
                except Exception as err2:
                    print(obj_download.payment_csv.name, traceback.format_exc())
                    KDPDownloadSaleLog.objects.create(
                        kdp_account=obj_download.kdp_account,
                        log=str(traceback.format_exc()),
                        type="analyze",
                    )
                    is_error = True
                    log_message = f"AccountID: {obj_download.kdp_account.pk} | Analyze Sales JSON: ERROR"
                    tags = {
                        "level": LogLevel.ERROR.value,
                        "username": obj_download.kdp_account.username,
                    }
                    # loki_logger.push(log_message=log_message, tags=tags)
    except:
        KDPDownloadSaleLog.objects.create(
            kdp_account=obj_download.kdp_account,
            log=str(traceback.format_exc()),
            type="analyze",
        )
        is_error = True
        log_message = (
            f"AccountID: {obj_download.kdp_account.pk} | Analyze Sales JSON: ERROR"
        )
        tags = {
            "level": LogLevel.ERROR.value,
            "username": obj_download.kdp_account.username,
        }
        # loki_logger.push(log_message=log_message, tags=tags)
