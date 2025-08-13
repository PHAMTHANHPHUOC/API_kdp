import arrow
import pandas

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django_tables2 import RequestConfig

from finance.tasks.receiving_bank import finance_banks_export_csv_task
from kdp.models import KDPPayment, KDPCurrency
from newmoon.decorators import superuser_required

from .filters import ServiceFilter, TransactionFilter, ReceivingBankFilter, TransactionUploadFilter
from .forms import ServiceForm
from .models import FService, Transaction, ReceivingBank, TransactionUpload
from .tables import ServiceTable, TransactionTable, ReceiveBankTable, TransactionUploadTable
from .tasks.transaction import finance_transactions_export_csv_task, read_transaction_csv, find_kdp_payment

User = get_user_model()


@login_required
@superuser_required
def list_service(request):
    data = request.GET.copy()

    qs = FService.objects.order_by("-created_at").all()

    _filter = ServiceFilter(request=request, data=data, queryset=qs)
    table = ServiceTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'finance/services.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        }
    )


@login_required
@superuser_required
def service_create(request):
    if request.method == "POST":
        form = ServiceForm(request.POST or None, request.FILES or None)
        if form.is_valid():
            form.save()
            messages.success(request, ("Your service was successfully added!"))
            return redirect("finance:list_service")
        else:
            messages.error(request, message = 'Error saving form', extra_tags = 'danger')
    else:
        form = ServiceForm()

    return render(
        request,
        "finance/service_create.html",
        {
            "form": form
        }
    )


@login_required
def assign_user_to_service(request):
    if request.method == 'POST':
        data = request.POST.copy()
        user_id = data['user_ids']
        obj_user = User.objects.get(id=user_id)
        if user_id:
            qs = FService.objects.order_by("-created_at").all()
            _filter = ServiceFilter(request=request, data=data, queryset=qs)
            _filter.qs.update(used_by=obj_user)
            return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
@superuser_required
def edit_service(request, id):
    obj_service = FService.objects.get(id=id)
    if request.method == 'POST':
        form = ServiceForm(request.POST, instance=obj_service)
        if form.is_valid():
            form.save()
            messages.success(request, "You successfully updated the Service")

            return render(request, 'finance/update_services.html', {'form': form})
    else:
        form = ServiceForm(instance=obj_service)

    return render(request, 'finance/update_services.html', {'form': form})


@login_required
@superuser_required
def list_transaction(request):
    data = request.GET.copy()

    qs = Transaction.objects.order_by("-created_at").all()

    _filter = TransactionFilter(request=request, data=data, queryset=qs)
    table = TransactionTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'finance/transactions.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        }
    )


@login_required
@superuser_required
def list_upload(request):
    data = request.GET.copy()

    qs = TransactionUpload.objects.order_by("-created_at").all()

    _filter = TransactionUploadFilter(request=request, data=data, queryset=qs)
    table = TransactionUploadTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'finance/transaction_uploads.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        }
    )


@login_required
@superuser_required
def transaction_import(request):
    return render(
        request,
        'finance/transaction_import.html',
        {
        }
    )


@login_required
def transaction_do_upload(request):
    if request.method == 'POST':
        my_file = request.FILES.get("file_newmoon")
        TransactionUpload.objects.create(
            upload_name=my_file.name,
            upload_file=my_file,
            upload_size=my_file.size
        )
        return HttpResponse("uploaded")
    return JsonResponse({'upload': 'false'})


@login_required
@superuser_required
def list_bank(request):
    data = request.GET.copy()

    qs = ReceivingBank.objects.order_by("-created_at").all()

    _filter = ReceivingBankFilter(request=request, data=data, queryset=qs)
    table = ReceiveBankTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'finance/banks.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        }
    )


@login_required
@superuser_required
def bulk_delete_upload(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = TransactionUpload.objects.order_by("-created_at").all()
        _filter = TransactionUploadFilter(request=request, data=data, queryset=qs)
        _filter.qs.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
@superuser_required
def transaction_analyze(request):
    if request.method == "POST":
        print("Se thong bao completed thong qua Notification Telegram")
        messages.success(request, "Se thong bao completed thong qua Notification Telegram")
        if settings.DEBUG:
            read_transaction_csv()
        else:
            read_transaction_csv.delay()

    base_url = reverse('finance:list_upload')
    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"

    return redirect(url)


@login_required
@superuser_required
def get_match_kdp_payment(request, id, day, amount):
    obj_transaction = get_object_or_404(Transaction, pk=id)
    items = []
    if request.method == 'GET':
        day_range_error = int(day)
        start = arrow.get(obj_transaction.received_at).shift(days=-day_range_error).date()
        end = arrow.get(obj_transaction.received_at).shift(days=day_range_error).date()
        amount_range_error = float(amount)
        amount_start = obj_transaction.amount - amount_range_error
        amount_end = obj_transaction.amount + amount_range_error
        kdp_payments = KDPPayment.objects.filter(kdp_account__bank_number=obj_transaction.bank.bank_number,
                                                 payout_amount__gte=amount_start, payout_amount__lte=amount_end,
                                                 currency_rate=obj_transaction.currency,
                                                 payment_date__gte=start, payment_date__lte=end)
        for obj_payment in kdp_payments:
            tran_id = obj_payment.finance_transaction.id if obj_payment.finance_transaction else ""
            team = obj_payment.kdp_account.team.code if obj_payment.kdp_account.team else ""
            item = {'id': obj_payment.id, 'account': obj_payment.kdp_account.username,
                    'team': team, 'payment_number': obj_payment.payment_number,
                    'marketplace': obj_payment.marketplace, 'sale_period': f'{obj_payment.sale_period_start} - {obj_payment.sale_period_end}',
                    'payment_date': obj_payment.payment_date, 'accrued_royalty': f'{obj_payment.accrued_royalty} {obj_payment.currency}',
                    'payout_amount': f'{obj_payment.payout_amount} {obj_payment.currency_rate}', 'bank_number': obj_payment.kdp_account.bank_number,
                    'transaction_id': tran_id
                    }
            items.append(item)

    return JsonResponse({"results": items})


@login_required
@superuser_required
def cal_transaction(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = Transaction.objects.all()
        _filter = TransactionFilter(request=request, data=data, queryset=qs)

        currencies = Transaction.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            if obj_currency:
                list_currency[currency['currency']] = obj_currency.rate

        list_transaction = _filter.qs.values('type', 'amount', 'currency')
        list_transaction1 = _filter.qs.values_list('type', 'currency').annotate(Sum('amount'))
        kdp = ''
        unknown = ''
        if not list_transaction1:
            return JsonResponse({"message": "failed"})
        for i in range(len(list_transaction1)):
            if list_transaction1[i][0] == "kdp":
                kdp += f'{"{:,}".format(round(list_transaction1[i][2],2))} {list_transaction1[i][1]} + '
            if list_transaction1[i][0] == "unknown":
                unknown += f'{"{:,}".format(round(list_transaction1[i][2],2))} {list_transaction1[i][1]} + '
        for obj_trans in list_transaction:
            obj_trans['total_USD'] = round(obj_trans['amount'] / list_currency.get(obj_trans['currency']), 2)

        df = pandas.DataFrame(list_transaction).get(
            ['type', 'total_USD'])
        total = df.groupby("type").sum().reset_index()
        products_list = total.values.tolist()
        data = {}
        for item in products_list:
            if str(item[0]) == "kdp":
                data[str(item[0]).capitalize()] = f'{"{:,}".format(round(item[1],2))} = {kdp.rstrip(" + ")}'
            if str(item[0]) == "unknown":
                data[str(item[0]).capitalize()] = f'{"{:,}".format(round(item[1], 2))} = {unknown.rstrip(" + ")}'

        return JsonResponse({"result": data})
    return JsonResponse({"message": "failed"})


@login_required
@superuser_required
def cal_transaction_for_team(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = Transaction.objects.all()
        _filter = TransactionFilter(request=request, data=data, queryset=qs)
        currencies = Transaction.objects.values('currency').annotate(total=Count('currency'))
        list_currency = {}
        for currency in currencies:
            obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
            if obj_currency:
                list_currency[currency['currency']] = obj_currency.rate

        list_transaction = _filter.qs.values('kdp_account__team__name', 'currency').annotate(total=Sum('amount'))
        list_team = _filter.qs.values('kdp_account__team__name').annotate(Count('kdp_account__team__name'))
        data = {}
        if not list_team:
            return JsonResponse({"message": "failed"})
        for item in list_team:
            if item['kdp_account__team__name']:
                data[item['kdp_account__team__name']] = []

        for item in list_transaction:
            if item['kdp_account__team__name']:
                data[item['kdp_account__team__name']].append({
                    item['currency']: item['total']
                })
        return JsonResponse({"result": data})
    return JsonResponse({"message": "failed"})


@login_required
@superuser_required
def approve_kdp_payment_for_transaction(request):
    if request.method == "POST":
        data = request.POST
        tran_id = data.get("tran_id")
        pay_id = data.get("pay_id")
        print(tran_id, pay_id)
        obj_transaction = get_object_or_404(Transaction, pk=tran_id)
        obj_payment = get_object_or_404(KDPPayment, pk=pay_id)
        if obj_payment.finance_transaction:
            return JsonResponse({"message": "failed", "note": "The KDP Payment has an transaction. Please check again"})
        if obj_transaction.type == "kdp":
            return JsonResponse({"message": "failed", "note": "The transaction has a kdp payment. Please check again"})
        obj_transaction.type = "kdp"
        obj_transaction.save()
        obj_payment.finance_transaction = obj_transaction
        obj_payment.finance_status = "approved"
        obj_payment.save()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed", "note": "Bad request"})


@login_required
@superuser_required
def transaction_approve(request):
    if request.method == "POST":
        print("transaction_approve - Se thong bao COMPLETED thong qua Notification Telegram")
        messages.success(request, "Se thong bao COMPLETED thong qua Notification Telegram")
        if settings.DEBUG:
            find_kdp_payment()
        else:
            find_kdp_payment.delay()
    base_url = reverse('finance:list_transaction')
    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"

    return redirect(url)


@login_required
@superuser_required
def get_info_receiving_bank(request):
    data = request.GET.copy()
    bank_id = data['bank_id']
    obj_bank = ReceivingBank.objects.get(id=bank_id)
    return JsonResponse({
        "id": obj_bank.id,
        "kdp_accounts": list(obj_bank.kdp_accounts.all().values('id', 'username'))
    })


@login_required
@superuser_required
def update_receiving_bank(request):
    if request.method == 'POST':
        data = request.POST.copy()
        list_acc = data['list_acc']
        bank_id = data['bank_id']
        obj_bank = ReceivingBank.objects.get(id=bank_id)
        if list_acc:
            acc_ids = [int(t) for t in list_acc.split(",")]
            if obj_bank.kdp_accounts.all():
                for obj_acc in obj_bank.kdp_accounts.all():
                    obj_acc.finance_bank = None
                    obj_acc.save()
            obj_bank.kdp_accounts.clear()
            for acc_id in acc_ids:
                obj_bank.kdp_accounts.add(acc_id)
            obj_bank.total_kdp_account = len(obj_bank.kdp_accounts.all())
            obj_bank.save()

            for obj_acc in obj_bank.kdp_accounts.all():
                obj_acc.finance_bank = obj_bank
                obj_acc.save()

        else:
            if obj_bank.kdp_accounts.all():
                for obj_acc in obj_bank.kdp_accounts.all():
                    obj_acc.finance_bank = None
                    obj_acc.save()

            obj_bank.kdp_accounts.clear()
            obj_bank.total_kdp_account = 0
            obj_bank.save()
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
def finance_transactions_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    finance_transactions_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse('finance:list_transaction')
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@superuser_required
def finance_banks_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    finance_banks_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse("finance:list_bank")
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)
