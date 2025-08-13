from datetime import date
import json
import pandas

from kdp.models import KDPProductPublish, KDPTeam, KDPCache
from newmoon.celery import app
from newmoon.utils import send_noti_telegram

from .payment import drop_down_date


@app.task(name="table_new_live_products", queue="hard")
def table_new_live_products():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            'today': handle_table_new_live_products('all_team', _date.get('today'), _date.get('today')),
            '7_days': handle_table_new_live_products('all_team', _date.get('7_days'), _date.get('today')),
            '2_weeks': handle_table_new_live_products('all_team', _date.get('2_weeks'), _date.get('today')),
        }}

        teams = KDPTeam.objects.all()
        for team in teams:
            data_json[team.name] = {
                'today': handle_table_new_live_products('all_team', _date.get('today'), _date.get('today')),
                '7_days': handle_table_new_live_products('all_team', _date.get('7_days'), _date.get('today')),
                '2_weeks': handle_table_new_live_products('all_team', _date.get('2_weeks'), _date.get('today')),
            }
        data_cache = json.dumps(data_json)
        try:
            KDPCache.objects.update_or_create(
                name='table_new_live_products_v2',
                defaults={'name': 'table_new_live_products_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Table New Live Products V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating ChartTable New Live Products V2 - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Table New Live Products V2 - FAILED - {e}")


def handle_table_new_live_products(team, start_date='', end_date='', all_time=False):
    base_queryset = KDPProductPublish.objects.filter(status='Live').order_by('publish_date')
    if team == 'all_team':
        if all_time:
            live_products = base_queryset
        else:
            live_products = base_queryset.filter(publish_date__range=(start_date, end_date))
    else:
        if all_time:
            live_products = base_queryset.filter(kdp_account__team=team)
        else:
            live_products = base_queryset.filter(kdp_account__team=team, publish_date__range=(start_date, end_date))

    if live_products:
        data = list(live_products.values('image_url', 'title', 'asin', 'publish_date', 'kdp_account__team__name'))
        df = pandas.DataFrame(data)
        df['publish_date'] = pandas.to_datetime(df['publish_date'], errors='coerce')
        df['publish_date'] = df['publish_date'].dt.strftime('%B %d, %Y')
        
        # Replace http with https and handle null/None values
        df['image_url'] = df.apply(lambda row: 
            'https://images-na.ssl-images-amazon.com' + row['image_url'][21:] if pandas.notnull(row['image_url']) 
            else f"https://images.amazon.com/images/P/{row['asin']}.01._SCTZZZZZZZ_.jpg", axis=1)
        
        return df.to_dict(orient='records')
    else:
        return [{
            'image_url': '0',
            'title': '0',
            'asin': '0',
            'kdp_account__team__name': '0',
            'publish_date': '0',
        }]
