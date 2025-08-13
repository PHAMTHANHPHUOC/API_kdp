from kdp.models import KDPAccount


def run():
    accounts = KDPAccount.objects.order_by("id").all()
    count = 0
    for account in accounts.iterator(chunk_size=100):
        latest_download_sale = account.latest_download_sale
        if latest_download_sale:
            account.latest_download_sale_date = account.latest_download_sale.created_at
            account.save()
            print(f"{count}. Account ID: {account.pk} | Latest Download Sale Date: {account.latest_download_sale_date}")

        count += 1
            