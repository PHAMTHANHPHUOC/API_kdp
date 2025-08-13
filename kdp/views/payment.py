import pandas
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q, Count
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPPaymentFilter
from kdp.models import KDPPayment, KDPPaymentHistory, KDPCurrency, KDPTeam
from kdp.tables import KDPPaymentTable
from newmoon.decorators import role_required
from ..csv.payment import csv_export_csv_payment_with_filter
from finance.models import Transaction
from ..tasks.kdp_chart import get_currency_model


@login_required
@role_required(["leader"])
def list_kdp_payment(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPPayment.objects.order_by("-payment_date").all()
    else:
        data['user_by'] = request.user.id
        # qs = KDPPayment.objects.filter(Q(kdp_account__user=request.user)).order_by("-payment_date")
        user_team = KDPTeam.objects.filter(leader=request.user).first()
        if user_team:
            qs = KDPPayment.objects.filter(kdp_account__team=user_team).order_by("-payment_date")
        else:
            qs = KDPPayment.objects.filter(Q(kdp_account__user=request.user)).order_by("-payment_date")

    _filter = KDPPaymentFilter(request=request, data=data, queryset=qs)
    table = KDPPaymentTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)
    return render(
        request,
        'kdp/payments.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
@role_required(["leader"])
def cal_kdp_payment(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            qs = KDPPayment.objects.all()
        else:
            data['user_by'] = request.user.id
            user_team = KDPTeam.objects.filter(leader=request.user).first()
            if user_team:
                qs = KDPPayment.objects.filter(kdp_account__team=user_team)
            else:
                # qs = KDPPayment.objects.filter(kdp_account__assigned_users=request.user).order_by("-payment_date")
                qs = KDPPayment.objects.filter(Q(kdp_account__user=request.user))

        _filter = KDPPaymentFilter(request=request, data=data, queryset=qs)
        payment = _filter.qs.values('status', 'currency', 'currency_rate').annotate(total=Sum('payout_amount'))
        # print(payment)
        total_payment = {'Paid': 0, 'Pending': 0, 'Failed': 0, 'Freeze': 0, 'Resolved': 0, 'Appeal': 0}
        list_currency = get_currency_model(KDPPayment)
        for item in payment:
            if item['status'] == 'Pending':
                total_payment['Pending'] += round(item['total'] / list_currency.get(item['currency']), 2)
            elif item['status'] == 'Paid':
                total_payment['Paid'] += round(item['total'] / list_currency.get(item['currency_rate']), 2)
            elif item['status'] == 'Failed':
                total_payment['Failed'] += round(item['total'] / list_currency.get(item['currency_rate']), 2)
            elif item['status'] == 'Freeze':
                total_payment['Freeze'] += round(item['total'] / list_currency.get(item['currency']), 2)
            elif item['status'] == 'Appeal':
                total_payment['Appeal'] += round(item['total'] / list_currency.get(item['currency']), 2)
            else:
                total_payment['Resolved'] += round(item['total'] / list_currency.get(item['currency']), 2)
        return JsonResponse(total_payment)
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_info_kdp_payment(request):
    data = request.GET.copy()
    if 'payment_id' in data:
        payment_id = data['payment_id']
        if request.user.is_superuser or request.user.role == 'leader':
            try:
                obj_payment = KDPPayment.objects.get(id=payment_id)
                if obj_payment.status == "Pending":
                    return JsonResponse({
                        "id": obj_payment.id,
                        "status": obj_payment.status,
                        "note": obj_payment.note,
                        "payout_amount": obj_payment.payout_amount,
                        "currency": obj_payment.currency_rate,
                    })
                else:
                    return JsonResponse({
                        "id": obj_payment.id,
                        "status": obj_payment.status,
                        "note": obj_payment.note,
                    })
            except:
                return JsonResponse({"message": "failed"})
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def update_kdp_payment(request):
    if request.method == 'POST':
        data = request.POST.copy()
        payment_id = data['id']
        status = data['status']
        note = data['note']
        if request.user.is_superuser or request.user.role == 'leader':
            if payment_id:
                list_value_old = {}
                obj_payment = KDPPayment.objects.get(id=payment_id)
                if not obj_payment.status == status:
                    list_value_old['change_status'] = [obj_payment.status, status]
                    obj_payment.status = status
                if not obj_payment.note and note == 'null':
                    pass
                elif not obj_payment.note == note:
                    list_value_old['change_note'] = [obj_payment.note, note]
                    obj_payment.note = note

                # handle payout_amount
                if payout_amount := data.get("payout_amount"):
                    obj_payment.payout_amount = payout_amount
                obj_payment.save()
                # handle History Payment
                if list_value_old:
                    for _type in list_value_old:
                        KDPPaymentHistory.objects.create(edited_by=request.user, action='update',
                                                         account_kdp=f"{obj_payment.kdp_account.id}-{obj_payment.kdp_account.username}",
                                                         type=_type, value_old=list_value_old[_type][0],
                                                         value_new=list_value_old[_type][1],
                                                         payment_number=obj_payment.payment_number)
                return JsonResponse({"message": "success"})
            else:
                return JsonResponse({"message": "Not found Payment"})
        else:
            return JsonResponse({"message": "unauthorized"})
    else:
        return JsonResponse({"message": "bad request"})


@login_required
def export_csv_payment_with_filter(request):
    return csv_export_csv_payment_with_filter(request=request)


@login_required
def cal_finance_payment(request):
    if request.user.is_superuser:
        currencies = Transaction.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            list_currency[currency['currency']] = obj_currency.rate

        paid = 0
        list_obj_payment = KDPPayment.objects.all().values('status').annotate(total=Sum('payout_amount'))
        for item in list_obj_payment:
            if item['status'] == 'Paid':
                paid += item['total']

        list_obj_finance = Transaction.objects.all().values('type', 'currency').annotate(total_amount=Sum('amount'))
        for obj_trans in list_obj_finance:
            obj_trans['total_amount_USD'] = round(obj_trans['total_amount'] / list_currency.get(obj_trans['currency']),
                                                  2)

        df = pandas.DataFrame(list_obj_finance).get(
            ['type', 'total_amount_USD'])
        total = df.groupby("type").sum().reset_index()
        products_list = total.values.tolist()
        data = {}
        for item in products_list:
            data[str(item[0]).capitalize()] = item[1]
        data['Paid'] = paid
        return JsonResponse({"result": data})
    return JsonResponse({"result": {'Paid': 0, 'Kdp': 0, 'Unknown': 0}})
