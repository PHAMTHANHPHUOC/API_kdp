from resources.models import ProxyService


def run():
    proxy = ProxyService.objects.all()
    for obj in proxy:
        ip = obj.ip.split('.')
        if len(ip) < 4:
            obj.delete()
    print("COMPLETED !!!")
