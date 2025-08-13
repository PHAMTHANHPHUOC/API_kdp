import os
import random

import ipinfo
import requests

from kdp.models import KDPAccount
from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from newmoon.worker_pool import spin_up_worker_pool
from resources.models import ProxyService


@app.task(name="resync_proxy_account_count", queue="hard")
def resync_proxy_account_count():
    list_obj_proxy = ProxyService.objects.all()
    if list_obj_proxy:
        for obj_proxy in list_obj_proxy:
            list_obj_acc = KDPAccount.objects.filter(browser__proxy_ip=obj_proxy.ip, browser__proxy_port=obj_proxy.port)
            obj_proxy.total_kdp_account = list_obj_acc.count()
            obj_proxy.save()
    print("Resync Proxy Account Count - COMPLETED")
    send_noti_telegram(msg=f"Resync Proxy Account Count - COMPLETED")


def check_proxy_status(worker_id, item_id):
    proxy = ProxyService.objects.get(id=item_id)
    print(f"Worker {worker_id} - Checking Proxy Status with ID {item_id}")
    ip = proxy.ip
    port = proxy.port
    username = proxy.username
    password = proxy.password

    if ip:
        urls = ["https://api.ipify.org/", "https://httpbin.org/ip"]
        url = random.choice(urls)

        proxies = {
            "http": f"http://{username}:{password}@{ip}:{port}",
            "https": f"http://{username}:{password}@{ip}:{port}",
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        try:
            res = requests.get(url=url, headers=headers, proxies=proxies, timeout=10)
            if res.status_code == 200:
                proxy.status = "live"
                proxy.save()
            else:
                proxy.status = "die"
                proxy.save()
        except requests.RequestException as e:
            proxy.status = "die"
            proxy.save()


@app.task(name="check_proxy_status_task", queue="hard")
def check_proxy_status_task():
    send_noti_telegram(msg=f"Check Proxy Status - Start")
    filters = {}
    spin_up_worker_pool(ProxyService, check_proxy_status, filters)
    send_noti_telegram(msg=f"Check Proxy Status - COMPLETED")


@app.task(name="scan_proxy_info_task", queue="hard")
def scan_proxy_info_task():
    send_noti_telegram(msg=f"Scan Proxy Info - Start")
    IPINFO_ACCESS_TOKEN = os.environ.get("IPINFO_ACCESS_TOKEN")
    handler = ipinfo.getHandler(IPINFO_ACCESS_TOKEN)
    proxies = ProxyService.objects.order_by("id")

    for proxy in proxies:
        details = handler.getDetails(proxy.ip)
        proxy.proxy_info = details.all
        proxy.country = details.country_name
        proxy.region = details.region
        proxy.city = details.city
        proxy.timezone = details.timezone
        proxy.save()
        
    send_noti_telegram(msg=f"Scan Proxy Info - COMPLETED")
