from datetime import date
import json
import re
import pandas

from django.db.models import Count, OuterRef, Subquery, Case, When, Value, CharField
from django.db.models.functions import Coalesce

from kdp.models import KDPTeam, KDPCache, KDPAccount
from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from resources.models import MailService
from .payment import drop_down_date


@app.task(name="chart_account_status", queue="hard")
def chart_account_status():
    try:
        data_json = {'all_team': handle_chart_account_status('all_team', all_time=True)}
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = handle_chart_account_status(team, all_time=True)

        data_cache = json.dumps(data_json)
        try:
            KDPCache.objects.update_or_create(
                name='chart_account_status_v2',
                defaults={'name': 'chart_account_status_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Account Status V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Account Status V2 - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Account Status V2 - FAILED - {e}")


def handle_chart_account_status(team, all_time=False):
    obj_account = KDPAccount.objects.select_related('team').order_by('status')
    data_labels = []
    data_account = []
    total_account = 0
    if team == 'all_team':
        list_acc = obj_account.values('status').annotate(total=Count('status'))
    else:
        list_acc = obj_account.filter(team=team).values('status').annotate(total=Count('status'))
    if list_acc:
        for item in list_acc:
            data_account.append(item['total'])
            data_labels.append(item['status'])
            total_account += item['total']
        return {'data': data_account, 'labels': data_labels,
                'total_account': total_account}
    else:
        return {'data': [0], 'labels': [0],
                'total_account': 0}
        
   
@app.task(name="chart_account_mail_status", queue="hard")
def chart_account_mail_status():
    try:
        data_json = {'all_team': handle_chart_account_mail_status(None)}
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = handle_chart_account_mail_status(team)
        
        data_cache = json.dumps(data_json)
        try:
            KDPCache.objects.update_or_create(
                name='chart_account_mail_status_v2',
                defaults={'name': 'chart_account_mail_status_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Account Mail Status V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Account Mail Status V2 - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Account Mail Status V2 - FAILED - {e}")


def handle_chart_account_mail_status(team):
    # Subquery to get the status of the first MailService for each KDPAccount
    mail_service_status = MailService.objects.filter(
        kdp_account=OuterRef('pk')
    ).values('status')[:1]

    # Base queryset
    accounts = KDPAccount.objects.annotate(
        mail_status=Coalesce(Subquery(mail_service_status), Value('no associated mail'))
    )

    # Apply team filter if specified
    if team:
        accounts = accounts.filter(team=team)

    # Count the occurrences of each mail status
    status_counts = accounts.values('mail_status').annotate(
        count=Count('id', distinct=True)
    ).order_by('mail_status')

    data_labels = []
    data_account = []
    total_account = accounts.count()  # Get the total count of accounts

    for item in status_counts:
        status = item['mail_status']
        count = item['count']
        data_labels.append(status)
        data_account.append(count)

    if total_account > 0:
        return {
            'data': data_account,
            'labels': data_labels,
            'total_account': total_account
        }
    else:
        return {
            'data': [0],
            'labels': ['No data'],
            'total_account': 0
        }
        

@app.task(name="chart_account_mail_scan_status", queue="hard")
def chart_account_mail_scan_status():
    try:
        data_json = {'all_team': handle_chart_account_mail_scan_status(None)}
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = handle_chart_account_mail_scan_status(team)
        
        data_cache = json.dumps(data_json)
        try:
            KDPCache.objects.update_or_create(
                name='chart_account_mail_scan_status_v2',
                defaults={'name': 'chart_account_mail_scan_status_v2', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Account Mail Scan Status V2 - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Account Mail Scan Status V2 - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Calculating Chart Account Mail Scan Status V2 - FAILED - {e}")


def extract_scan_status(scan_status):
    if not scan_status:
        return 'None'
    match = re.search(r'(\w+)$', scan_status)
    if match:
        status = match.group(1)
        return status if status in ['OK', 'FAIL'] else 'None'
    return 'None'


def handle_chart_account_mail_scan_status(team):
    # Subquery to get the scan_status of the first MailService for each KDPAccount
    mail_service_scan_status = MailService.objects.filter(
        kdp_account=OuterRef('pk')
    ).values('scan_status')[:1]

    # Base queryset
    accounts = KDPAccount.objects.annotate(
        mail_scan_status=Case(
            When(mailservice__isnull=False, 
                 then=Subquery(mail_service_scan_status)),
            default=Value(None),
            output_field=CharField(),
        )
    )

    # Apply team filter if specified
    if team:
        accounts = accounts.filter(team=team)

    # Extract and count the occurrences of each scan status
    status_counts = accounts.annotate(
        extracted_status=Case(
            When(mail_scan_status__isnull=True, then=Value('None')),
            When(mail_scan_status__endswith=' - OK', then=Value('OK')),
            When(mail_scan_status__endswith=' - FAIL', then=Value('FAIL')),
            default=Value('None'),
            output_field=CharField(),
        )
    ).values('extracted_status').annotate(
        count=Count('id', distinct=True)
    ).order_by('extracted_status')

    data_labels = []
    data_account = []
    total_account = accounts.count()  # Get the total count of accounts

    for item in status_counts:
        status = item['extracted_status']
        count = item['count']
        data_labels.append(status)
        data_account.append(count)

    if total_account > 0:
        return {
            'data': data_account,
            'labels': data_labels,
            'total_account': total_account
        }
    else:
        return {
            'data': [0],
            'labels': ['No data'],
            'total_account': 0
        }


@app.task(name="chart_used_date", queue="hard")
def chart_used_date():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart_used_date('all_team', _date.get('2_weeks'), _date.get('today'), everyday=True),
        }}
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart_used_date(team, _date.get('2_weeks'), _date.get('today'), everyday=True),
            }
            data_cache = json.dumps(data_json)
            try:
                obj, created = KDPCache.objects.update_or_create(
                    name='chart_used_date',
                    defaults={'name': 'chart_used_date', 'cache': data_cache, 'updated': date.today()},
                )
            except Exception as e:
                send_noti_telegram(msg=f"Calculating Chart Use Date - FAILED - update cache - {e}")
            send_noti_telegram(msg="Calculating Chart Use Date  - COMPLETED")

    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Use Date - FAILED - {ex}")


def handle_chart_used_date(team, start_date='', end_date='', everyday=False, all_time=False):
    obj_all_account = KDPAccount.objects.all()
    data_categories = []
    data_use_date = []
    total_use_date = 0

    if team == 'all_team':
        list_account = obj_all_account.filter(daily_date__range=(start_date, end_date)) \
            .values('daily_date') \
            .annotate(total=Count('daily_date'))
    else:
        list_account = obj_all_account.filter(team=team, daily_date__range=(start_date, end_date)) \
            .values('daily_date') \
            .annotate(total=Count('daily_date'))
    if not list_account:
        return {
            'data': (
                {'name': 'Used Date', 'type': 'bar', 'color': '#c4dce8', 'data': [0]},
            ),
            'labels': ['0'],
            'total': 0,
        }
    else:
        if everyday:
            format_date = '%m-%d-%Y'
        else:
            format_date = '%m-%Y'

        df = pandas.DataFrame(list_account).get(["daily_date", "total"])
        df['daily_date'] = pandas.to_datetime(df['daily_date'], errors='coerce')
        result = df.groupby([df['daily_date'].dt.strftime(format_date)],
                            sort=False).sum().reset_index().to_dict('records')
        for item in result:
            if item.get('daily_date'):
                data_categories.append(item.get('daily_date'))
            data_use_date.append(round(item.get('total'), 2))
            total_use_date += item.get('total')

        return {
            'data': (
                {'name': 'Used Date', 'type': 'bar', 'color': '#c4dce8', 'data': data_use_date},
            ),
            'labels': data_categories,
            'total': round(total_use_date, 2),
        }


@app.task(name="chart_status_account", queue="hard")
def chart_status_account():
    try:
        _date = drop_down_date()
        data_json = {'all_team': {
            '2_weeks': handle_chart_status_account('all_team', _date.get('2_weeks'), _date.get('today'), everyday=True),
            'last_30_days': handle_chart_status_account('all_team', _date.get('30_days'), _date.get('today'),everyday=True),
            'this_month': handle_chart_status_account('all_team', _date.get('this_month'), _date.get('today'),
                                                      everyday=True),
            'last_month': handle_chart_status_account('all_team', _date.get('last_month'),
                                                      _date.get('last_day_of_prev_month'),
                                                      everyday=True),
            '3_months': handle_chart_status_account('all_team', _date.get('start_3_months'), _date.get('today')),
            '6_months': handle_chart_status_account('all_team', _date.get('start_6_months'), _date.get('today')),
            '12_months': handle_chart_status_account('all_team', _date.get('start_12_months'), _date.get('today')),
            # 'all_time': handle_chart('all_team', all_time=True),
        }}
        list_team = KDPTeam.objects.all()
        for team in list_team:
            data_json[team.name] = {
                '2_weeks': handle_chart_status_account(team, _date.get('2_weeks'), _date.get('today'), everyday=True),
                'last_30_days': handle_chart_status_account(team, _date.get('30_days'), _date.get('today'),everyday=True),
                'this_month': handle_chart_status_account(team, _date.get('this_month'), _date.get('today'),
                                                          everyday=True),
                'last_month': handle_chart_status_account(team, _date.get('last_month'),
                                                          _date.get('last_day_of_prev_month'),
                                                          everyday=True),
                '3_months': handle_chart_status_account(team, _date.get('start_3_months'), _date.get('today')),
                '6_months': handle_chart_status_account(team, _date.get('start_6_months'), _date.get('today')),
                '12_months': handle_chart_status_account(team, _date.get('start_12_months'), _date.get('today')),
                # 'all_time': handle_chart(team, all_time=True),
            }
        data_cache = json.dumps(data_json)
        try:
            obj, created = KDPCache.objects.update_or_create(
                name='chart_status_account',
                defaults={'name': 'chart_status_account', 'cache': data_cache, 'updated': date.today()},
            )
        except Exception as e:
            send_noti_telegram(msg=f"Calculating Chart Status Account - FAILED - update cache - {e}")
        send_noti_telegram(msg="Calculating Chart Status Account - COMPLETED")
    except Exception as ex:
        send_noti_telegram(msg=f"Calculating Chart Status Account - FAILED - {ex}")


def handle_chart_status_account(team, start_date='', end_date='', everyday=False, all_time=False):
    object_status_account = KDPAccount.objects.all()
    data_categories = []
    closed = []
    locked = []
    suspended = []
    terminated = []
    total_status_account = 0

    if team == 'all_team':
        if all_time:
            status_account = object_status_account \
                .values('date_die', 'status') \
                .annotate(total=Count('status'))
        else:
            status_account = object_status_account.filter(date_die__range=(start_date, end_date)) \
                .values('date_die', 'status') \
                .annotate(total=Count('status'))
    else:
        if all_time:
            status_account = object_status_account.filter(team=team) \
                .values('date_die', 'status') \
                .annotate(total=Count('status'))
        else:
            status_account = object_status_account.filter(team=team,
                                                          date_die__range=(start_date, end_date)) \
                .values('date_die', 'status') \
                .annotate(total=Count('status'))
    if not status_account:
        return {
            'data': (
                {'name': 'Suspended', 'color': '#ffc107', 'type': 'bar', 'data': [0]},
                {'name': 'Locked', 'color': '#343a40', 'type': 'bar', 'data': [0]},
                {'name': 'Closed', 'color': '#6c757d', 'type': 'bar', 'data': [0]},
                {'name': 'Terminated', 'color': '#dc3545', 'type': 'bar', 'data': [0]},
            ),
            'labels': ['0'],
            'total': 0,
        }
    else:
        if everyday:
            format_date = '%m-%d-%Y'
        else:
            format_date = '%m-%Y'

        df = pandas.DataFrame(status_account).get(['date_die', 'status', 'total'])
        print(df)
        df['date_die'] = pandas.to_datetime(df['date_die'], errors='coerce')
        result = df.groupby([df['date_die'].dt.strftime(format_date), 'status'], sort=False).sum().pivot_table(
            'total', ['date_die'], 'status').reset_index().to_dict('records')
        for status in result:
            if status.get('date_die'):
                data_categories.append(status.get('date_die'))


            if not status.get('closed') or status.get('closed') != status.get('closed'):
                closed.append(0)
            else:
                closed.append(round(status.get('closed')))
                total_status_account += status.get('closed')

            if not status.get('locked') or status.get('locked') != status.get('locked'):
                locked.append(0)
            else:
                locked.append(round(status.get('locked')))
                total_status_account += status.get('locked')

            if not status.get('suspended') or status.get('suspended') != status.get('suspended'):
                suspended.append(0)
            else:
                suspended.append(round(status.get('suspended')))
                total_status_account += status.get('suspended')

            if not status.get('terminated') or status.get('terminated') != status.get('terminated'):
                terminated.append(0)
            else:
                terminated.append(round(status.get('terminated')))
                total_status_account += status.get('terminated')
        return {
            'data': (
                {'name': 'Suspended', 'color': '#ffc107', 'type': 'bar', 'data': suspended},
                {'name': 'Locked', 'color': '#343a40', 'type': 'bar', 'data': locked},
                {'name': 'Closed', 'color': '#6c757d', 'type': 'bar', 'data': closed},
                {'name': 'Terminated', 'color': '#dc3545', 'type': 'bar', 'data': terminated},
            ),
            'labels': data_categories,
            'total': round(total_status_account),
        }
