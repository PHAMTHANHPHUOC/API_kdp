import traceback
from kdp.models import KDPPayment
from finance.models import Transaction


def run():
    for obj_tran in Transaction.objects.filter(type="kdp"):
        payments = KDPPayment.objects.filter(finance_transaction=obj_tran)
        if len(payments) > 1:
            print(obj_tran)
        if payments:
            obj_tran.kdp_account = payments[0].kdp_account
            obj_tran.save()
    print("FINISHED!")
