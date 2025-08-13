from kdp.models import KDPAccount


def run():
    KDPAccount.objects.filter(status="closed").update(status="terminated")
    print("FINISHED !!!!")


