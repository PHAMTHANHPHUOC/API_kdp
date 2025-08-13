from datetime import date, timedelta

import arrow
import gspread
import pandas
from django.db.models import Sum, Count, Q
from oauth2client.service_account import ServiceAccountCredentials
from slugify import slugify

from kdp.models import KDPProductPublish, KDPSale, KDPCurrency, KDPAccount, KDPPayment, KDPCriteriaTag, KDPTeam, KDPProductTag
from finance.models import Transaction
from django.conf import settings
from newmoon.celery import app
from newmoon.utils import send_noti_telegram


@app.task(name="cal_total_product_sale", queue="hard")
def cal_total_product_sale():
    # start = time.time()
    start = arrow.now()
    # Array Currency in Sale
    currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
    list_currency = {}
    for currency in currencies:
        obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
        list_currency[currency['currency']] = obj_currency.rate

    # Handle Total Units Sold and Total Royalty - KDP Product
    _total_units_sold_kdp_product_publish = KDPSale.objects.values('kdp_product_publish__id', 'currency').annotate(
        total_units_sold=Sum('units_sold'), total_royalty=Sum('royalty'))

    for item in _total_units_sold_kdp_product_publish:
        item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)

    df = pandas.DataFrame(_total_units_sold_kdp_product_publish).get(
        ['kdp_product_publish__id', 'total_royalty_USD', 'total_units_sold'])
    total = df.groupby("kdp_product_publish__id").sum().reset_index()
    products_list = total.values.tolist()

    for item in products_list:
        try:
            obj_pro = KDPProductPublish.objects.get(id=item[0])
            obj_pro.total_royalty = round(item[1], 2)
            obj_pro.total_units_sold = item[2]
            obj_pro.save()
        except:
            pass

    # Handle Total Sale and Total Units Sold and Total Royalty - KDP Account
    _total_sale = KDPSale.objects.values('kdp_account__id', 'currency').annotate(total_units_sold=Sum('units_sold'),
                                                                                   total_order=Count('kdp_account__id'),
                                                                                   total_royalty=Sum('royalty'))
    for item in _total_sale:
        item['total_royalty_USD'] = round(item['total_royalty'] / list_currency.get(item['currency']), 2)
    df = pandas.DataFrame(_total_sale).get(['kdp_account__id', 'total_royalty_USD', 'total_units_sold', 'total_order'])
    total = df.groupby("kdp_account__id").sum().reset_index()
    account_list = total.values.tolist()
    for item in account_list:
        try:
            obj_acc = KDPAccount.objects.get(id=item[0])
            obj_acc.total_royalty = round(item[1], 2)
            obj_acc.total_order = item[3]
            obj_acc.total_units_sold = item[2]
            obj_acc.save()
        except:
            pass

    # Calculate Payment
    KDPAccount.objects.all().update(
        total_payment_paid=0,
        units_payment_paid=0,
        total_payment_pending=0,
        units_payment_pending=0,
        total_payment_failed=0,
        units_payment_failed=0,
    )

    for status in ["Paid", "Failed", "Pending"]:
        try:
            _total_payments = KDPPayment.objects.filter(status=status).values("kdp_account__id",
                                                                              "currency_rate", ).annotate(
                total_units=Count('kdp_account__id'), total_payout_amount=Sum('payout_amount')
            )
            print(_total_payments)
            for item in _total_payments:
                if item.get("currency_rate"):
                    item['total_payout_amount_USD'] = round(
                        item['total_payout_amount'] / list_currency.get(item['currency_rate']), 2)
                else:
                    item['total_payout_amount_USD'] = round(item['total_payout_amount'], 2)
            df = pandas.DataFrame(_total_payments).get(['kdp_account__id', 'total_payout_amount_USD', 'total_units'])
            total = df.groupby("kdp_account__id").sum().reset_index()
            account_list = total.values.tolist()
            for item in account_list:
                try:
                    obj_acc = KDPAccount.objects.get(id=item[0])
                    if status == "Paid":
                        obj_acc.total_payment_paid = round(item[1], 2)
                        obj_acc.units_payment_paid = item[2]
                    elif status == "Pending":
                        obj_acc.total_payment_pending = round(item[1], 2)
                        obj_acc.units_payment_pending = item[2]
                    elif status == "Failed":
                        obj_acc.total_payment_failed = round(item[1], 2)
                        obj_acc.units_payment_failed = item[2]
                    obj_acc.save()
                except:
                    pass
        except:
            pass

    # end = time.time()
    end = arrow.now()
    print(f"update date sale and payment: COMPLETED - {end - start}")
    send_noti_telegram(msg=f"update date sale and payment: COMPLETED - {end - start}")

    return 'Done'


@app.task(name="check_amazon_id_exists", queue="hard")
def check_amazon_id_exists():
    name_tag = 'Amazon_exists'
    obj_criteria_tag, created = KDPCriteriaTag.objects.get_or_create(
        name=name_tag,
        defaults={'name': name_tag, 'slug': slugify(name_tag)},
    )
    try:
        obj_account_exists = KDPAccount.objects.values('amazon_id').annotate(exists=Count('amazon_id')).filter(
            exists__gt=2)
        if obj_account_exists:
            for item in obj_account_exists:
                obj_accounts = KDPAccount.objects.filter(amazon_id=item['amazon_id'])
                if obj_accounts:
                    for _obj_acc in obj_accounts:
                        _obj_acc.criteria_tags.add(obj_criteria_tag)
        send_noti_telegram(msg=f"check amazon id exists: COMPLETED")
    except:
        send_noti_telegram(msg=f"check amazon id exists: FAILD")

    return 'done'


@app.task(name="check_bank_ending", queue="hard")
def check_bank_ending():
    name_tag = 'bank_ending_different'
    obj_criteria_tag, created = KDPCriteriaTag.objects.get_or_create(
        name=name_tag,
        defaults={'name': name_tag, 'slug': slugify(name_tag)},
    )
    obj_accounts = KDPAccount.objects.all()
    for _obj in obj_accounts:
        if _obj.bank_ending:
            bank_number = _obj.bank_number[-len(_obj.bank_ending):len(_obj.bank_number)]
            if not bank_number == _obj.bank_ending:
                _obj.criteria_tags.add(obj_criteria_tag)
    send_noti_telegram(msg=f"check bankending id exists: COMPLETED")
    return 'done'


@app.task(name="check_date_sale_account", queue="hard")
def check_date_sale_account():
    try:
        tag_1_week, created = KDPCriteriaTag.objects.get_or_create(name='sale_1_week', defaults={'name': 'sale_1_week',
                                                                                        'slug': slugify('sale_1_week')})
        tag_2_week, created = KDPCriteriaTag.objects.get_or_create(name='sale_2_weeks',
                                                          defaults={'name': 'sale_2_weeks',
                                                                    'slug': slugify('sale_2_weeks')})
        tag_3_week, created = KDPCriteriaTag.objects.get_or_create(name='sale_3_weeks',
                                                          defaults={'name': 'sale_3_weeks',
                                                                    'slug': slugify('sale_3_weeks')})
        tag_1_month, created = KDPCriteriaTag.objects.get_or_create(name='sale_1_month',
                                                           defaults={'name': 'sale_1_month',
                                                                     'slug': slugify('sale_1_month')})
        tag_10_sale, created = KDPCriteriaTag.objects.get_or_create(name='10_sale_1_month',
                                                           defaults={'name': '10_sale_1_month',
                                                                     'slug': slugify('10_sale_1_month')})
        list_acc = KDPAccount.objects.filter(
            Q(criteria_tags=tag_1_week) | Q(criteria_tags=tag_2_week) | Q(criteria_tags=tag_3_week) | Q(
                criteria_tags=tag_1_month) | Q(criteria_tags=tag_10_sale))
        if list_acc:
            for obj_acc in list_acc:
                # Clear tag
                obj_acc.criteria_tags.remove(tag_1_week)
                obj_acc.criteria_tags.remove(tag_2_week)
                obj_acc.criteria_tags.remove(tag_3_week)
                obj_acc.criteria_tags.remove(tag_1_month)
                obj_acc.criteria_tags.remove(tag_10_sale)

        range_30_date = (date.today() - timedelta(days=30)).isoformat()
        list_obj_team = KDPTeam.objects.all()
        if list_obj_team:
            for obj_team in list_obj_team:
                list_obj_acc = KDPAccount.objects.filter(assigned_users=obj_team.leader)
                for obj_acc in list_obj_acc:
                    list_30_date = KDPSale.objects.filter(kdp_account=obj_acc, ordered_at__gt=range_30_date)
                    if 10 > len(list_30_date) > 0:
                        obj_acc.criteria_tags.add(tag_10_sale)
                    else:
                        last_obj_sale = KDPSale.objects.filter(kdp_account=obj_acc).order_by('-ordered_at').first()
                        if last_obj_sale:
                            last_date = last_obj_sale.ordered_at
                        else:
                            last_date = obj_acc.created_at.date()
                        num_date = date.today() - last_date
                        if int(num_date.days) >= 30:
                            obj_acc.criteria_tags.add(tag_1_month)
                        elif int(num_date.days) >= 21:
                            obj_acc.criteria_tags.add(tag_3_week)
                        elif int(num_date.days) >= 14:
                            obj_acc.criteria_tags.add(tag_2_week)
                        elif int(num_date.days) >= 7:
                            obj_acc.criteria_tags.add(tag_1_week)
        send_noti_telegram(msg=f"Check date sale account - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Check date sale account - FAILED - {e}")


@app.task(name="find_transaction", queue="hard")
def find_transaction():
    number_range_error = 5
    for obj_payment in KDPPayment.objects.filter(finance_status='pending', status='Paid'):
        start = arrow.get(obj_payment.payment_date).shift(days=-number_range_error)
        end = arrow.get(obj_payment.payment_date).shift(days=number_range_error)
        transactions = Transaction.objects.filter(bank__bank_number=obj_payment.kdp_account.bank_number,
                                                  amount=obj_payment.payout_amount,
                                                  currency=obj_payment.currency_rate,
                                                  received_at__gte=start, received_at__lte=end)
        if len(transactions) == 1:
            obj_payment.finance_status = "approved"
            obj_payment.finance_transaction = transactions[0]
            obj_payment.save()
            transactions[0].type = "kdp"
            transactions[0].save()

    send_noti_telegram(msg=f"KDP Payment find transaction - COMPLETED")


@app.task(name="scan_product_tag", queue="hard")
def scan_product_tag():
    try:
        scope = ['https://spreadsheets.google.com/feeds', 'https://www.googleapis.com/auth/drive']
        creds = ServiceAccountCredentials.from_json_keyfile_dict(settings.GGSHEET_JSON_CONFIG, scope)
        gc = gspread.authorize(creds)
        spreadsheet_id = '1Evc8EAagdCwowaJFSbq8TIV-qlzK_NlJcx7QIpqF6rY'
        sheet_name = 'scan_product_tag'
        wks = gc.open_by_key(spreadsheet_id)
        worksheet = wks.worksheet(sheet_name)
        records = worksheet.get_all_records()

        products = KDPProductPublish.objects.filter(type__isnull=True)
        for product in products:
            main_title = product.title.split(':')[0]
            for item in records:
                _type = item.get('product_type', None)
                _tag = item.get('product_tag', None)
                _compare = item.get('compare_product', None)
                if _compare:
                    list_compare = str(_compare).split("|")
                    for item_compare in list_compare:
                        if item_compare.lower() in main_title.lower() and item_compare:
                            product.type = _type
                            product.save()
                            break
                else:
                    if _type and not _tag:
                        if str(_type).lower() in main_title.lower():
                            product.type = _type
                            product.save()
                            break
                    if _type and _tag:
                        if _type == product.type:
                            if str(_tag).lower() in product.title.lower():
                                product_tag = KDPProductTag.objects.filter(name__icontains=str(_tag).lower()).first()
                                if not product_tag:
                                    product_tag = KDPProductTag.objects.create(name=_tag, slug=slugify(_tag),
                                                                               description=_tag)
                                product.tags.add(product_tag)
        send_noti_telegram(msg=f"Scan Product Type + Tag - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Scan Product Type + Tag - FAILED - {e}")


@app.task(name="scan_last_date_order", queue="hard")
def scan_last_date_order():
    try:
        # reset finance status
        obj_acc = KDPAccount.objects.exclude(Q(finance_status__isnull=True) | Q(finance_status__icontains=''))
        if obj_acc:
            obj_acc.update(finance_status='')

        accounts = KDPAccount.objects.all()
        for acc in accounts:
            obj_sale = KDPSale.objects.filter(kdp_account=acc).order_by("-ordered_at").first()
            check_update = False
            if obj_sale:
                acc.last_date_order = obj_sale.ordered_at
                check_update = True
            obj_payment = KDPPayment.objects.filter(kdp_account=acc).exclude(status='Paid').exclude(status='Resolved').exclude(status='Freeze')
            if obj_payment:
                acc.finance_status = str(obj_payment.first().status).lower()
                check_update = True
            if check_update:
                acc.save()

        send_noti_telegram(msg=f"Scan Last date order Account - COMPLETED")
    except Exception as e:
        send_noti_telegram(msg=f"Scan Last date order Account - FAILED - {e}")
