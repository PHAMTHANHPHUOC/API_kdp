from datetime import date, datetime, timedelta
import os
from django.db.models import Count
from kdp.models import KDPAccount, KDPProductPublish, KDPSale
from newmoon.loki import LogLevel, LokiLogger
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


loki_logger = LokiLogger()
SYSTEM_USERNAME = os.environ.get("SYSTEM_USERNAME")


@app.task(name="alert_uploaded_products_and_sales", queue="hard")
def alert_uploaded_products_and_sales():
    try:
        # Get yesterday's date
        yesterday = datetime.now() - timedelta(days=1)

        # Extract the year, month, and day
        year = yesterday.year
        month = yesterday.month
        day = yesterday.day

        # Create datetime objects for the start and end of the day
        start_of_day = datetime(year, month, day, 0, 0, 0)
        end_of_day = datetime(year, month, day, 23, 59, 59)

        # Convert to Unix timestamps
        start_timestamp = int(start_of_day.timestamp())
        end_timestamp = int(end_of_day.timestamp())
        
        product_info_query = '{application="autokdp", environment="prod", level="INFO"} |= "Upload product status"'
        product_warning_query = '{application="autokdp", environment="prod", level="WARN"} |= "Upload product status"'
        sales_info_query = '{application="autokdp", environment="prod", level="INFO"} |= "Upload sale status"'
        sales_warning_query = '{application="autokdp", environment="prod", level="WARN"} |= "Upload sale status"'

        total_product_info_entries_returned = loki_logger.get_total_entries_returned(product_info_query, start_timestamp, end_timestamp)
        total_product_warning_entries_returned = loki_logger.get_total_entries_returned(product_warning_query, start_timestamp, end_timestamp)
        total_sales_info_entries_returned = loki_logger.get_total_entries_returned(sales_info_query, start_timestamp, end_timestamp)
        total_sales_warning_entries_returned = loki_logger.get_total_entries_returned(sales_warning_query, start_timestamp, end_timestamp)

        # Send notifications
        send_noti_telegram(msg=f'{yesterday.strftime("%B %d, %Y")}: {total_product_info_entries_returned} INFO products, {total_product_warning_entries_returned} WARNING products')
        send_noti_telegram(msg=f'{yesterday.strftime("%B %d, %Y")}: {total_sales_info_entries_returned} INFO sales, {total_sales_warning_entries_returned} WARNING sales')
    except Exception as e:
        send_noti_telegram(msg=f"Alert Uploaded Products and Sales - FAILED - {e}")


@app.task(name="alert_recent_total_sales", queue="hard")
def alert_recent_total_sales():
    try:
        one_date_before = (date.today() - timedelta(days=1)).isoformat()
        two_date_before = (date.today() - timedelta(days=2)).isoformat()
        three_date_before = (date.today() - timedelta(days=3)).isoformat()
        four_date_before = (date.today() - timedelta(days=4)).isoformat()

        total_sales_one_date_before = KDPSale.objects.filter(
            ordered_at=one_date_before
        ).count()

        total_sales_two_date_before = KDPSale.objects.filter(
            ordered_at=two_date_before
        ).count()
        total_sales_two_date_before = KDPSale.objects.filter(
            ordered_at=date.today()
        ).count()

        total_sales_three_date_before = KDPSale.objects.filter(
            ordered_at=three_date_before
        ).count()

        total_sales_four_date_before = KDPSale.objects.filter(
            ordered_at=four_date_before
        ).count()

        msg = f"Total sales for the last 4 days:\n"
        msg += f"{one_date_before}: {total_sales_one_date_before}\n"
        msg += f"{two_date_before}: {total_sales_two_date_before}\n"
        msg += f"{three_date_before}: {total_sales_three_date_before}\n"
        msg += f"{four_date_before}: {total_sales_four_date_before}"

        # Send notifications
        send_noti_telegram(msg=msg)

    except Exception as e:
        send_noti_telegram(msg=f"Alert Recent Total Sales - FAILED - {e}")


@app.task(name="monitor_product_stats", queue="hard")
def monitor_product_stats():
    try:
        send_noti_telegram(msg=f"Monitor Products Stats - START")

        # Products without publish date
        products_missing_publish_date_count = KDPProductPublish.objects.filter(publish_date__isnull=True, status='live', kdp_account__status='active', total_units_sold__gt=0).count()
        total_products_count = KDPProductPublish.objects.count()
        percentage = (products_missing_publish_date_count / total_products_count) * 100

        if percentage > 2:
            log_message = f"Products with missing publish date: {products_missing_publish_date_count} | Total products: {total_products_count} | Percentage: {percentage}"
            tags = {
                "level": LogLevel.WARNING.value,
                "username": SYSTEM_USERNAME,
            }
            loki_logger.push(log_message=log_message, tags=tags)
        else:
            log_message = f"Products with missing publish date: {products_missing_publish_date_count} | Total products: {total_products_count} | Percentage: {percentage}"
            tags = {
                "level": LogLevel.INFO.value,
                "username": SYSTEM_USERNAME,
            }
            loki_logger.push(log_message=log_message, tags=tags)

        # Product growing trends
        tags = {
            "level": LogLevel.INFO.value,
            "username": SYSTEM_USERNAME,
        }

        total_published_products_count = KDPProductPublish.objects.count()
        log_message = f"Total Product Publish: {total_published_products_count}"
        loki_logger.push(log_message=log_message, tags=tags)

        todays_published_products_count = KDPProductPublish.objects.filter(created_at__date=datetime.now().date()).count()
        log_message = f"Total Product Publish Today: {todays_published_products_count}"
        loki_logger.push(log_message=log_message, tags=tags)

        # Product Publish Status
        product_publish_status_counts = (
            KDPProductPublish.objects.values("status")
            .annotate(count=Count("status"))
            .order_by("status")
        )
        for item in product_publish_status_counts:
            log_message = f"Product Publish Status: {item['status']} | Total: {item['count']}"
            loki_logger.push(log_message=log_message, tags=tags)

        send_noti_telegram(msg=f"Monitor Products Stats - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Monitor Products Stats - FAILED - {e}")


@app.task(name="monitor_account_stats", queue="hard")
def monitor_account_stats():
    try:
        send_noti_telegram(msg=f"Monitor Account Stats - START")
        tags = {
            "level": LogLevel.INFO.value,
            "username": SYSTEM_USERNAME,
        }

        # Account Status
        status_counts = KDPAccount.objects.values('status').annotate(count=Count('status')).order_by('status')
        for item in status_counts:
            log_message=f"Account Status: {item['status']} | Total: {item['count']}"
            loki_logger.push(log_message=log_message, tags=tags)

        total_count = KDPAccount.objects.count()

        log_message=f"Account Status: all | Total: {total_count}"
        loki_logger.push(log_message=log_message, tags=tags)

        # Accounts without any products
        accounts_without_product_count = KDPAccount.objects.annotate(num_product_publish=Count('kdpproductpublish')).filter(num_product_publish=0, status='active').count()
        log_message = f"Accounts without products: {accounts_without_product_count}"
        loki_logger.push(log_message=log_message, tags=tags)
        send_noti_telegram(msg=f"Monitor Account Stats - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Monitor Account Stats - FAILED - {e}")


@app.task(name="monitor_account_latest_uploaded_sale", queue="hard")
def monitor_account_latest_uploaded_sale():
    try:
        send_noti_telegram(msg=f"Monitor Account Latest Uploaded Sale - START")
        accounts = (
            KDPAccount.objects.prefetch_related("kdpdownloadsale_set")
            .order_by("id")
            .all()
        )
        today = datetime.now().date()

        for account in accounts.iterator(chunk_size=100):
            latest_download_sale_date = account.latest_download_sale_date

            if latest_download_sale_date:
                if latest_download_sale_date.date() < (today - timedelta(days=3)):
                    log_message = f"AccountID: {account.pk} | Latest uploaded sale date: {latest_download_sale_date}"
                    tags = {
                        "level": LogLevel.WARNING.value,
                        "username": account.username,
                        "auto_version": f"{account.auto_version}",
                        "status": account.status,
                    }
                    loki_logger.push(log_message=log_message, tags=tags)
                else:
                    log_message = f"AccountID: {account.pk} | Latest uploaded sale date: {latest_download_sale_date}"
                    tags = {
                        "level": LogLevel.INFO.value,
                        "username": account.username,
                        "auto_version": f"{account.auto_version}",
                        "status": account.status,
                    }
                    loki_logger.push(log_message=log_message, tags=tags)

            else:
                log_message = f"AccountID: {account.pk} | No uploaded sale found"
                tags = {
                    "level": LogLevel.INFO.value,
                    "username": account.username,
                    "auto_version": f"{account.auto_version}",
                    "status": account.status,
                }
                loki_logger.push(log_message=log_message, tags=tags)

        send_noti_telegram(msg=f"Monitor Account Latest Uploaded Sale - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Monitor Account Latest Uploaded Sale - FAILED - {e}")


@app.task(name="monitor_account_total_sales", queue="hard")
def monitor_account_total_sales():
    try:
        send_noti_telegram(msg=f"Monitor Account Total Sales - START")
        accounts = KDPAccount.objects.filter(total_order__gt=0)

        for account in accounts.iterator(chunk_size=100):
            if account.status == "active":
                log_message = f"AccountID: {account.pk} | Total Sales: {account.total_order}"
                tags = {
                    "level": LogLevel.INFO.value,
                    "username": account.username,
                    "auto_version": f"{account.auto_version}",
                    "status": account.status,
                }
                loki_logger.push(log_message=log_message, tags=tags)
            else:
                log_message = (
                    f"AccountID: {account.pk} | Total Sales: {account.total_order}"
                )
                tags = {
                    "level": LogLevel.WARNING.value,
                    "username": account.username,
                    "auto_version": f"{account.auto_version}",
                    "status": account.status,
                }
                loki_logger.push(log_message=log_message, tags=tags)

        send_noti_telegram(msg=f"Monitor Account Total Sales - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Monitor Account Total Sales - FAILED - {e}")


@app.task(name="monitor_eoffice_heartbeat", queue="hard")
def monitor_eoffice_heartbeat():
    try:
        send_noti_telegram(msg=f"Monitor Eoffice Heartbeat - START")
        monitor_product_stats.delay()
        monitor_account_stats.delay()
        monitor_account_total_sales.delay()
        alert_uploaded_products_and_sales.delay()
        alert_recent_total_sales.delay()
        send_noti_telegram(msg=f"Monitor Eoffice Heartbeat - COMPLETED")

    except Exception as e:
        send_noti_telegram(msg=f"Monitor Eoffice Heartbeat - FAILED - {e}")
