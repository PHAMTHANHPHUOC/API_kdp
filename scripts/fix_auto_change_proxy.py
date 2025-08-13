from datetime import date, timedelta

from browser.models import FingerBrowser
from kdp.models import KDPAccountHistory, KDPAccount
from resources.models import ProxyService
from django.contrib.auth import get_user_model

User = get_user_model()


def run():
    try:
        user = User.objects.filter(username='lieukk@newmoon.team').first()
        list_proxy_live = ProxyService.objects.all().exclude(country__icontains='VN').exclude(country__icontains='Australia') \
            .filter(status='live', total_kdp_account__lt=10).values('ip', 'port', 'username', 'password').order_by(
            'total_kdp_account')
        obj_browser = []
        today = date.today()
        history = KDPAccountHistory.objects.filter(created_at__day=today.day, created_at__month=today.month,
                                                   created_at__year=today.year, type='change_proxy',
                                                   edited_by__username='lieukk@newmoon.team')
        if history:
            for obj in history:
                proxy = obj.value_new.split(':')
                list_browser_error = FingerBrowser.objects.filter(proxy_ip=proxy[0], proxy_port=proxy[1])
                for item in list_browser_error:
                    obj_browser.append(item)

        while obj_browser:
            for item in list_proxy_live:
                if obj_browser:
                    finger = obj_browser.pop()
                    proxy_old = {'ip': finger.proxy_ip, 'port': finger.proxy_port}
                    finger.proxy_ip = item['ip']
                    finger.proxy_port = item['port']
                    finger.proxy_user = item['username']
                    finger.proxy_pass = item['password']
                    finger.save()
                    obj_account_kdp = KDPAccount.objects.filter(browser=finger).first()
                    if obj_account_kdp:
                        KDPAccountHistory.objects.create(edited_by=user, action='update',
                                                         account_kdp=f"{obj_account_kdp.id}-{obj_account_kdp.username}",
                                                         type='change_proxy',
                                                         value_old=f"{proxy_old['ip']}:{proxy_old['port']}",
                                                         value_new=f"{item['ip']}:{item['port']}")
                else:
                    break
        print(f"COMPLETED!!!!!")
    except Exception as e:
        print(f"FAILED -- {e} ")
