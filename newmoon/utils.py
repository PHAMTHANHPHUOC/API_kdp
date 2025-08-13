import requests
import os
from django.conf import settings
import logging #code thêm
from django.contrib import messages

logger = logging.getLogger(__name__)#code thêm

def send_noti_telegram(msg):
    print("send_noti_telegram", msg)
    try:
        if settings.DEBUG:
            return True

        if os.getenv('DJANGO_SETTINGS_MODULE') == "newmoon.settings.staging":
            api_key = "5275765598:AAEPm4V8hcey79n1xoTYcTPEC1eftPURbec"
            group_id = "-1002137654989"
            topic_id = "325885"
            api_send_msg = f"https://api.telegram.org/bot{api_key}/sendMessage?chat_id={group_id}&message_thread_id={topic_id}&text={msg}"
            r = requests.get(url=api_send_msg)
            r.raise_for_status()
            
        elif os.getenv('DJANGO_SETTINGS_MODULE') == "newmoon.settings.production":
            api_key = "5275765598:AAEPm4V8hcey79n1xoTYcTPEC1eftPURbec"
            bot_name = "newmoon_kdp_alert_bot"
            group_id = "-1002137654989"
            topic_id = "172417"
            api_send_msg = f"https://api.telegram.org/bot{api_key}/sendMessage?chat_id={group_id}&message_thread_id={topic_id}&text={msg}"
            r = requests.get(url=api_send_msg)
            r.raise_for_status()
    except:
        pass
    return True


def send_csv_export_notification(msg):
    print("send_noti_telgram_export_csv", msg)
    message = "Null"
    
    try:
        
        if settings.DEBUG:
            return True

            
        if os.getenv('DJANGO_SETTINGS_MODULE') == "newmoon.settings.staging":
            api_key = "5275765598:AAEPm4V8hcey79n1xoTYcTPEC1eftPURbec"
            group_id = "-1002137654989"
            topic_id = "325885"


            proxy_user = "tnm"
            proxy_pass = "tnm"
            proxy_ip = "38.170.213.110"
            proxy_port = "8800"

            proxy_url = f"http://{proxy_user}:{proxy_pass}@{proxy_ip}:{proxy_port}"

            proxies = {
                "http": proxy_url,
                "https": proxy_url
            }


            api_send_msg = f"https://api.telegram.org/bot{api_key}/sendMessage?chat_id={group_id}&message_thread_id={topic_id}&text={msg}"
            r = requests.get(url=api_send_msg,proxies=proxies)
            r.raise_for_status()
            
        elif os.getenv('DJANGO_SETTINGS_MODULE') == "newmoon.settings.production":
            api_key = "5275765598:AAEPm4V8hcey79n1xoTYcTPEC1eftPURbec"
            group_id = "-1002137654989"
            topic_id = "337599"

            proxy_user = "tnm"
            proxy_pass = "tnm"
            proxy_ip = "38.170.213.110"
            proxy_port = "8800"

            proxy_url = f"http://{proxy_user}:{proxy_pass}@{proxy_ip}:{proxy_port}"

            proxies = {
                "http": proxy_url,
                "https": proxy_url
            }

            api_send_msg = f"https://api.telegram.org/bot{api_key}/sendMessage?chat_id={group_id}&message_thread_id={topic_id}&text={msg}"
            message = f"Thành công {r.status_code} - {r.text}"
            r = requests.get(url=api_send_msg, proxies=proxies)
            r.raise_for_status()
    except requests.exceptions.RequestException as e:
        pass
    return True


def human_readable_size(size, decimal_places=3):
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024.0:
            break
        size /= 1024.0
    return f"{size:.{decimal_places}f}{unit}"
