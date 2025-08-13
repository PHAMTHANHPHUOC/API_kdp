from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.filters import KDPCustomerCareFilter
from kdp.models import KDPCustomerCare, KDPAccount, KDPAccountHistory, KDPPayment, KDPPaymentHistory
from kdp.tables import KDPCustomerCareTable


@login_required
def list_kdp_customer_care(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPCustomerCare.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        qs = KDPCustomerCare.objects.order_by("-created_at").filter(kdp_account__assigned_users=request.user)

    _filter = KDPCustomerCareFilter(request=request, data=data, queryset=qs)
    table = KDPCustomerCareTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/customer_care.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def create_care_account_history(request):
    if request.method == "POST":
        data = request.POST.copy()
        if 'account_id' in data:
            obj_acc = KDPAccount.objects.get(id=data['account_id'])
            obj_acc.is_care = True
            obj_acc.save()
            obj_create = KDPCustomerCare.objects.create(edited_by=request.user, type='care_account',
                                                        kdp_account=obj_acc, reason=data["reason"],
                                                        content=data["content"])

            KDPAccountHistory.objects.create(edited_by=request.user, action='update',
                                             account_kdp=f"{obj_acc.id}-{obj_acc.username}",
                                             type='care_account',
                                             value_new=f'{obj_create.id}')
            return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@login_required
def create_care_payment_history(request):
    if request.method == "POST":
        data = request.POST.copy()
        obj_payment = KDPPayment.objects.get(id=data['payment_id'])
        obj_payment.is_care = True
        obj_payment.save()
        obj_create = KDPCustomerCare.objects.create(edited_by=request.user, type='care_payment',
                                                    kdp_account=obj_payment.kdp_account, reason=data["reason"],
                                                    content=data["content"])
        KDPPaymentHistory.objects.create(edited_by=request.user, action='update',
                                         account_kdp=f"{obj_payment.kdp_account.id}-{obj_payment.kdp_account.username}",
                                         type='care_payment', value_new=f'{obj_payment.id}',
                                         payment_number=obj_payment.payment_number)

        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})
