from datetime import datetime
# from celery.worker.state import requests
import requests
from kdp.models import KDPCurrency
from newmoon.celery import app


@app.task(bind=True, name="update_currencies_rate", queue="hard")
def update_currencies_rate(self):
    # Handle rate + updated
    # url_fetch_all = 'https://api.fastforex.io/fetch-all?api_key=9bc2f59028-9573e26e71-ra2d7u'
    url_fetch_all = 'https://api.currencyapi.com/v3/latest?apikey=qN36jedemUcoedq8hzslfro3wPA5aueA4UgkoJvS'
    response_fetch_all = requests.get(url_fetch_all)
    # print(response_fetch_all)
    if response_fetch_all.status_code == 200 and response_fetch_all.status_code:
        data_fetch_all = response_fetch_all.json()
        print(data_fetch_all)
        for item in data_fetch_all['data']:
            obj, created = KDPCurrency.objects.update_or_create(
                currency=item, defaults={'currency': data_fetch_all["data"][item]["code"], 'rate': data_fetch_all["data"][item]["value"],
                                         'updated': datetime.strptime(data_fetch_all['meta']['last_updated_at'], '%Y-%m-%dT%H:%M:%SZ')})

    # Handle Name
    # url_currencies = 'https://api.fastforex.io/currencies?api_key=9bc2f59028-9573e26e71-ra2d7u'
    # response_currencies = requests.get(url_currencies)
    # if response_currencies.status_code == 200 and response_currencies.status_code:
    #     data_currencies = response_currencies.json()
    #
    #     for item in data_currencies['currencies']:
    #         obj, created = KDPCurrency.objects.update_or_create(
    #             currency=item, defaults={'currency': item, 'name': data_currencies['currencies'][item]}, )

    return 'done'