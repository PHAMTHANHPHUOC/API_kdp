from celery.result import AsyncResult
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django_tables2 import RequestConfig

from kdp.models import KDPTeam
from newmoon.decorators import superuser_required, role_required
from resources.filters import (
    InfoServiceFilter,
    ProxyServiceFilter,
    MailServiceFilter,
    SupplierFilter,
    MailServicePublisherFilter,
)
from resources.models import InfoService, ProxyService, MailService, Supplier
from resources.tables import (
    InfoServiceTable,
    ProxyServiceTable,
    MailServiceTable,
    SupplierTable,
    MailServicePublisherTable,
)
from resources.tasks.mail_service import resources_mails_export_csv_task
from .csv.export_proxy import (
    export_csv_proxy_with_filter as csv_export_csv_proxy_with_filter,
)
from .tasks.import_sheets import import_info, import_supplier, import_mail, import_proxy, replace_proxy
from .tasks.proxy_service import check_proxy_status_task, scan_proxy_info_task


@superuser_required
def list_info_service(request):
    data = request.GET.copy()
    qs = InfoService.objects.order_by("-created_at").all()
    _filter = InfoServiceFilter(request=request, data=data, queryset=qs)
    table = InfoServiceTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=20)

    return render(
        request,
        "resources/info.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )


@superuser_required
def list_proxy_service(request):
    data = request.GET.copy()
    qs = ProxyService.objects.order_by("-created_at").all()
    _filter = ProxyServiceFilter(request=request, data=data, queryset=qs)
    table = ProxyServiceTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=20)

    return render(
        request,
        "resources/proxy.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )


@superuser_required
def list_supplier(request):
    data = request.GET.copy()
    qs = Supplier.objects.order_by("-created_at").all()
    _filter = SupplierFilter(request=request, data=data, queryset=qs)
    table = SupplierTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=20)

    return render(
        request,
        "resources/supplier.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )


@role_required(["publisher"])
def list_mail_service(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = (
            MailService.objects.order_by("-created_at")
            .select_related("kdp_account")
            .all()
        )
        _filter = MailServiceFilter(request=request, data=data, queryset=qs)
        table = MailServiceTable(_filter.qs)
    else:
        data["user_by"] = request.user.id
        user_team = KDPTeam.objects.filter(
            Q(leader=request.user) | Q(assigned_users=request.user)
        ).first()
        qs = (
            MailService.objects.filter(kdp_account__team=user_team)
            .select_related("kdp_account", "kdp_account__team")
            .order_by("-created_at")
        )
        _filter = MailServicePublisherFilter(request=request, data=data, queryset=qs)
        table = MailServicePublisherTable(_filter.qs)

    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=20)

    return render(
        request,
        "resources/mail.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )


@role_required(["publisher"])
def cal_mail_service_stats(request):
    if request.method == "POST":
        data = request.POST.copy()
        if request.user.is_superuser:
            qs = MailService.objects.order_by("-created_at").select_related('kdp_account').all()
            _filter = MailServiceFilter(request=request, data=data, queryset=qs)
        else:
            data["user_by"] = request.user.id
            user_team = KDPTeam.objects.filter(
                Q(leader=request.user) | Q(assigned_users=request.user)
            ).first()
            qs = (
                MailService.objects.filter(kdp_account__team=user_team)
                .select_related("kdp_account", "kdp_account__team")
                .order_by("-created_at")
            )
            _filter = MailServicePublisherFilter(
                request=request, data=data, queryset=qs
            )

        total_with_kdp_account = _filter.qs.filter(kdp_account__isnull=False).count()
        total_without_kdp_account = _filter.qs.filter(kdp_account__isnull=True).count()
        total_hotmails = _filter.qs.filter(type="hotmail").count()
        total_gmails = _filter.qs.filter(type="gmail").count()
        total_email = _filter.qs.filter(type="email").count()
        total_none_type = _filter.qs.filter(type=None).count()

        return JsonResponse(
            {
                "total_with_kdp_account": total_with_kdp_account,
                "total_without_kdp_account": total_without_kdp_account,
                "total_hotmails": total_hotmails,
                "total_gmails": total_gmails,
                "total_email": total_email,
                "total_none_type": total_none_type,
            }
        )
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def import_info_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if "sheets_id" in data:
            sheets_id = data["sheets_id"]
            sheet_name = data["sheet_name"]
            print(f"data: {data}")
            process_import = import_info.delay(sheets_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@superuser_required
def import_supplier_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if "sheets_id" in data:
            sheets_id = data["sheets_id"]
            sheet_name = data["sheet_name"]
            process_import = import_supplier.delay(sheets_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@superuser_required
def import_mail_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if "sheets_id" in data:
            sheets_id = data["sheets_id"]
            sheet_name = data["sheet_name"]
            process_import = import_mail.delay(sheets_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@superuser_required
def import_proxy_to_sheets(request):
    if request.method == "POST":
        data = request.POST.copy()
        if "sheet_id" in data:
            sheet_id = data["sheet_id"]
            sheet_name = data["sheet_name"]
            process_import = import_proxy.delay(sheet_id, sheet_name)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@login_required
def import_status(request):
    data = request.GET.copy()
    task_id = data["task_id"]
    res = AsyncResult(str(task_id))
    if res.status == "SUCCESS" and res.result:
        result = str(res.result).split(",")
        num_success = result.pop(0)
        info_exists = ",".join(result)
        return JsonResponse(
            {
                "message": res.status,
                "num_success": num_success,
                "info_exists": info_exists,
            }
        )
    else:
        return JsonResponse(
            {
                "message": res.status,
            }
        )


@superuser_required
def replace_proxy_from_sheet(request):
    if request.method == "POST":
        data = request.POST.copy()
        if "sheet_id" in data:
            process_import = replace_proxy.delay(request_user_id=request.user.id, data=data)
            task_id = process_import.id
            return JsonResponse({"task_id": task_id})
    return JsonResponse({"message": "failed"})


@login_required
def replace_status(request):
    data = request.GET.copy()
    task_id = data["task_id"]
    res = AsyncResult(str(task_id))
    if res.status == "SUCCESS" and res.result:
        result = str(res.result).split(",")
        num_success = result.pop(0)
        info_exists = ",".join(result)
        return JsonResponse(
            {
                "message": res.status,
                "num_success": num_success,
                "info_exists": info_exists,
            }
        )
    else:
        return JsonResponse(
            {
                "message": res.status,
            }
        )


@superuser_required
def bulk_edit_mail(request):
    if request.method == "POST":
        data = request.POST.copy()
        password = data["bulk_password"]
        mail_2fa = data["bulk_mail_2fa"]
        note = data["bulk_note"]
        qs = MailService.objects.order_by("-created_at").all()
        _filter = MailServiceFilter(request=request, data=data, queryset=qs)
        for obj_mail in _filter.qs:
            if password:
                obj_mail.password = password
            if mail_2fa:
                obj_mail.mail_2fa = mail_2fa
            if note:
                obj_mail.note = note
            obj_mail.save()
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
def bulk_edit_proxy(request):
    if request.method == "POST":
        data = request.POST.copy()
        note = data["bulk_note"]
        qs = ProxyService.objects.order_by("-created_at").all()
        _filter = ProxyServiceFilter(request=request, data=data, queryset=qs)
        for _obj in _filter.qs:
            if note:
                _obj.note = note
                _obj.save()
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
def bulk_edit_info(request):
    if request.method == "POST":
        data = request.POST.copy()
        note = data["bulk_note"]
        qs = InfoService.objects.order_by("-created_at").all()
        _filter = InfoServiceFilter(request=request, data=data, queryset=qs)
        for _obj in _filter.qs:
            if note:
                _obj.note = note
                _obj.save()
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
def bulk_edit_supplier(request):
    if request.method == "POST":
        data = request.POST.copy()
        phone = data["bulk_phone"]
        address = data["bulk_address"]
        note = data["bulk_note"]
        qs = Supplier.objects.order_by("-created_at").all()
        _filter = SupplierFilter(request=request, data=data, queryset=qs)
        for _obj in _filter.qs:
            if phone:
                _obj.phone = phone
            if address:
                _obj.mail_2fa = address
            if note:
                _obj.note = note
            _obj.save()
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
def create_supplier(request):
    if request.method == "POST":
        data = request.POST.copy()
        obj_created = Supplier.objects.create(
            name=data["name"],
            phone=data["phone"],
            address=data["address"],
            note=data["note"],
        )
        return JsonResponse({"message": "success"})
    return JsonResponse({"message": "failed"})


@superuser_required
@login_required
def bulk_delete_mail(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = MailService.objects.order_by("-created_at").all()
        _filter = MailServiceFilter(request=request, data=data, queryset=qs)
        _filter.qs.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@superuser_required
def export_csv_proxy_with_filter(request):
    return csv_export_csv_proxy_with_filter(request=request)


@superuser_required
def delete_proxy(request):
    if request.method == "POST":
        data = request.POST.copy()
        proxy_id = data["id"]
        obj_proxy = ProxyService.objects.filter(id=proxy_id).first()
        obj_proxy.delete()
        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Page not found"})


@superuser_required
def get_info_proxy(request):
    data = request.GET.copy()
    proxy_id = data["proxy_id"]
    obj_proxy = ProxyService.objects.filter(id=proxy_id).first()
    if obj_proxy:
        return JsonResponse(
            {
                "id": obj_proxy.id,
                "ip": obj_proxy.ip,
                "port": obj_proxy.port,
                "username": obj_proxy.username,
                "password": obj_proxy.password,
                "type": obj_proxy.type,
            }
        )
    else:
        return JsonResponse({"message": "Not found Proxy"})


@superuser_required
def update_proxy(request):
    if request.method == "POST":
        data = request.POST.copy()
        proxy_id = data["id"]
        obj_proxy = ProxyService.objects.filter(id=proxy_id).first()
        if obj_proxy:
            if request.user.is_superuser:
                obj_proxy.ip = data["ip"]
                obj_proxy.port = data["port"]
                obj_proxy.username = data["username"]
                obj_proxy.password = data["password"]
                obj_proxy.type = data["type"]
                obj_proxy.save()
            return JsonResponse({"message": "Success"})
        else:
            return JsonResponse({"message": "Not Found Proxy"})
    else:
        return JsonResponse({"message": "Page not found"})


@superuser_required
def bulk_delete_proxy(request):
    if request.method == "POST":
        data = request.POST.copy()
        qs = ProxyService.objects.order_by("-created_at").all()
        _filter = ProxyServiceFilter(request=request, data=data, queryset=qs)
        _filter.qs.delete()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
@superuser_required
def check_proxy_status_view(request):
    if request.method == "POST":
        check_proxy_status_task.delay()

    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    base_url = reverse('resources:list_proxy_service')
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@login_required
@superuser_required
def scan_proxy_info_view(request):
    if request.method == "POST":
        scan_proxy_info_task.delay()

    data = request.POST.copy()
    if "csrfmiddlewaretoken" in data:
        del data["csrfmiddlewaretoken"]
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    base_url = reverse("resources:list_proxy_service")
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@role_required(["publisher"])
def resources_mails_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    resources_mails_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse("resources:list_mail_service")
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)
