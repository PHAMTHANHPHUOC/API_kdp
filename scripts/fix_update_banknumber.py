from finance.models import ReceivingBank
from kdp.models import KDPAccount


def run():
    try:
        obj_account = KDPAccount.objects.all()
        for acc in obj_account:
            if acc.bank_number:
                re_bank = ReceivingBank.objects.filter(bank_number=acc.bank_number).first()
                acc.finance_bank = re_bank
                acc.save()
    except Exception as e:
        print(e)
    print("FINISHED !!!!")
