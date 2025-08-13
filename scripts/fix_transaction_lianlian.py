from finance.models import Transaction


def run():
    try:
        obj_transaction = Transaction.objects.all().filter(service__provider="lian_lian")
        if obj_transaction:
            for transaction in obj_transaction:
                transaction.description = transaction.description.strip('\t')
                transaction.currency = transaction.currency.strip('\t')
                transaction.status = transaction.status.strip('\t')
                transaction.save()
    except Exception as e:
        print(e)
    print('Finished !!!!!!')