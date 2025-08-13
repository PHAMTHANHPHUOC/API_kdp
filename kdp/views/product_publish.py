import pandas
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count, F, Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.urls import reverse
from django_tables2 import RequestConfig

from kdp.filters import KDPAuthorFilter, KDPBookTypeFilter, KDPNicheFilter, KDPProductPublishFilter
from kdp.models import KDPAccount, KDPBookType, KDPNiche, KDPProductPublish, KDPProductTag, KDPSale
from kdp.tables import KDPAuthorTable, KDPBookTypeTable, KDPNicheTable, KDPProductPublishTable
from kdp.tasks.product_publish import import_product_info_task, kdp_products_products_export_csv_task
from newmoon.decorators import role_required, superuser_required

#######################################################
# Products

@role_required(["leader", "rnd", "designer", "indexer", "sub_leader"])
def list_kdp_product_publish(request):
    data = request.GET.copy()

    if request.user.is_superuser:
        qs = (
            KDPProductPublish.objects.order_by(
                F("last_edit_date").desc(nulls_last=True)
            )
            .select_related("kdp_account", "kdp_account__team")
            .all()
        )
    elif request.user.role == "leader":
        data["user_by"] = request.user.id
        qs = (
            KDPProductPublish.objects.select_related("kdp_account", "kdp_account__team")
            .prefetch_related("kdpsale_set", "kdp_account__tags")
            .filter(
                Q(related_users=request.user)
                | Q(kdp_account__team__leader=request.user)
            )
            .order_by(F("last_edit_date").desc(nulls_last=True))
            .all()
        )
    else:
        data["user_by"] = request.user.id
        permission_cutoff_date = request.user.permission_cutoff_date
        qs = (
            KDPProductPublish.objects.select_related("kdp_account", "kdp_account__team")
            .prefetch_related("kdpsale_set", "kdp_account__tags")
            .filter(
                related_users=request.user, last_edit_date__gte=permission_cutoff_date
            )
            .order_by(F("last_edit_date").desc(nulls_last=True))
            .all()
        )

    _filter = KDPProductPublishFilter(request=request, data=data, queryset=qs)
    filtered_qs = _filter.qs.distinct()
    table = KDPProductPublishTable(filtered_qs)

    if not (request.user.is_superuser or request.user.role == "leader"):
        table.exclude = ("marketplace", "kdp_account", "action_column")

    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=30)

    return render(
        request,
        "kdp/product_publish/product_publish.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )


@login_required
def get_info_kdp_product_publish(request):
    data = request.GET.copy()
    product_id = data['product_id']
    if product_id:
        obj_product = KDPProductPublish.objects.filter(id=product_id).first()
        return JsonResponse({
            "id": obj_product.id,
            "title": obj_product.title,
            "author": obj_product.author,
            "asin": obj_product.asin,
            "tags": list(obj_product.tags.all().values('id', 'name')),
            "book_type": {
                "id": obj_product.book_type.id if obj_product.book_type is not None else "",
                "code": obj_product.book_type.code if obj_product.book_type is not None else "",
            },
            "related_users": list(obj_product.related_users.all().values('id', 'username')),
        })
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
@role_required(["leader"])
def update_kdp_product_publish(request):
    if request.method == "POST":
        data = request.POST.copy()
        tag_ids = data['tag_ids']
        book_type_id = data['book_type_id']
        user_ids = data['user_ids']
        book_type = KDPBookType.objects.filter(id=book_type_id).first()
        obj_product = KDPProductPublish.objects.filter(id=data['id']).first()

        obj_product.tags.clear()
        if tag_ids:
            tags = tag_ids.split(',')
            for tag in tags:
                obj_product.tags.add(tag)

        if user_ids:
            obj_product.related_users.clear()
            split_user_ids = user_ids.split(",")
            for user_id in split_user_ids:
                obj_product.related_users.add(user_id)

        if book_type_id:
            obj_product.book_type = book_type
        
        obj_product.save()

        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
def get_all_product_tags(request):
    tags = KDPProductTag.objects.all().order_by("-id").values('id', 'name')
    return JsonResponse({"tags": list(tags)})


@login_required
@role_required(["leader"])
def bulk_edit_product_publish(request):
    if request.method == "POST":
        data = request.POST.copy()
        tag_ids = data['tag_ids']
        user_ids = data["user_ids"]
        book_type_id = data['book_type_id']
        book_type = KDPBookType.objects.filter(id=book_type_id).first()
        if request.user.is_superuser:
            qs = KDPProductPublish.objects.order_by("-created_at").all()
        else:
            data['user_by'] = request.user.id
            qs = KDPProductPublish.objects.order_by("-created_at").filter(kdp_account__team__leader=request.user)
        _filter = KDPProductPublishFilter(request=request, data=data, queryset=qs)

        for obj_product in _filter.qs:
            if tag_ids:
                for _tag in [int(t) for t in tag_ids.split(",")]:
                    obj_product.tags.add(_tag)
            
            if user_ids:
                obj_product.related_users.clear()
                split_user_ids = user_ids.split(",")
                for user_id in split_user_ids:
                    obj_product.related_users.add(user_id)

            if book_type_id != "-1":
                obj_product.book_type = book_type
            
            obj_product.save()
        return JsonResponse({"message": "success"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
@role_required(["leader"])
def bulk_delete_product_publish_tag(request):
    if request.method == "POST":
        data = request.POST.copy()
        delete_tag = data['delete_tag']
        if delete_tag:
            if request.user.is_superuser or request.user.role == "leader":
                qs = KDPProductPublish.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPProductPublish.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = KDPProductPublishFilter(request=request, data=data, queryset=qs)

            dict_tag = delete_tag.split(',')

            for obj_product in _filter.qs:
                for _tag in dict_tag:
                    obj_product.tags.remove(_tag)
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def cal_status_product_publish(request):
    if request.method == "POST":
        data = request.POST.copy()

        if request.user.is_superuser:
            qs = KDPProductPublish.objects.all()
        elif request.user.role == "leader":
            data["user_by"] = request.user.id
            qs = KDPProductPublish.objects.filter(
                Q(related_users=request.user)
                | Q(kdp_account__team__leader=request.user)
            ).order_by("-created_at")
        else:
            data["user_by"] = request.user.id
            permission_cutoff_date = request.user.permission_cutoff_date
            qs = KDPProductPublish.objects.filter(
                related_users=request.user, last_edit_date__gte=permission_cutoff_date
            ).order_by("-created_at")

        _filter = KDPProductPublishFilter(request=request, data=data, queryset=qs)
        filtered_qs = _filter.qs.distinct()

        marketplace_filter = data.get("marketplace")
        sale_filter = Q(kdp_product_publish__in=filtered_qs)
        if marketplace_filter:
            sale_filter &= Q(marketplace=marketplace_filter)

        total_units_sold = (
            KDPSale.objects.filter(sale_filter).aggregate(
                total=Sum("units_sold") - Sum("units_refunded")
            )["total"]
            or 0
        )
        product_publish = filtered_qs.values("status").annotate(
            total=Count("id", distinct=True)
        )

        total_status = {
            "total_units_sold": total_units_sold,
        }

        if product_publish:
            df = (
                pandas.DataFrame(product_publish)
                .get(["status", "total"])
                .groupby("status")
                .sum()
                .reset_index()
                .to_dict("records")
            )
            for item in df:
                total_status[item["status"]] = round(item["total"], 2)
            return JsonResponse(total_status)
        else:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@role_required(["leader"])
def kdp_products_products_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    kdp_products_products_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse('kdp:list_product_publish')
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@superuser_required
def import_product_info(request):
    data = request.POST.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    import_product_info_task.delay(data=data)
    return JsonResponse({"message": "success"})


#######################################################
# Niches

@login_required
def list_niche(request):
    data = request.GET.copy()
    qs = KDPNiche.objects.order_by("-created_at").all()

    _filter = KDPNicheFilter(request=request, data=data, queryset=qs)
    table = KDPNicheTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/product_publish/niche/niche.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def get_all_niches(request):
    niches = KDPNiche.objects.values('id', 'code').order_by('code')
    return JsonResponse({"niches": list(niches)})


@role_required(["leader"])
def create_niche(request):
    if request.method == "POST":
        if request.user.is_superuser or request.user.role == "leader":
            data = request.POST.copy()
            niche = data['niche']
            sub_niche = data['sub_niche']
            code = data['code'] or None
            KDPNiche.objects.create(niche=niche, sub_niche=sub_niche, code=code)
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@role_required(["leader"])
def get_info_niche(request):
    data = request.GET.copy()
    niche_id = data["niche_id"]
    niche = KDPNiche.objects.filter(id=niche_id).first()
    if niche:
        return JsonResponse(
            {
                "id": niche.id,
                "niche": niche.niche,
                "sub_niche": niche.sub_niche,
                "code": niche.code,
            }
        )
    else:
        return JsonResponse({"message": "Niche Not Found"})


@role_required(["leader"])
def update_niche(request):
    if request.method == "POST":
        data = request.POST.copy()
        niche_id = data["id"]
        niche = KDPNiche.objects.filter(id=niche_id).first()
        if niche:
            niche.type = data["niche"]
            niche.sub_type = data["sub_niche"]
            niche.code = data["code"]
            niche.save()
            return JsonResponse({"message": "Success"})
        else:
            return JsonResponse({"message": "Niche Not Found"})


@role_required(["leader"])
def delete_niche(request):
    if request.method == "POST":
        data = request.POST.copy()
        niche_id = data["id"]
        niche = KDPNiche.objects.filter(id=niche_id).first()
        niche.delete()
        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Niche not found"})


#######################################################
# Book Types

@login_required
def list_book_type(request):
    data = request.GET.copy()
    qs = KDPBookType.objects.order_by("-created_at").all()

    _filter = KDPBookTypeFilter(request=request, data=data, queryset=qs)
    table = KDPBookTypeTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=20)

    return render(
        request,
        'kdp/product_publish/book_type/book_type.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
        },
    )


@login_required
def get_all_book_types(request):
    book_types = KDPBookType.objects.values('id', 'code').order_by('code')
    return JsonResponse({"book_types": list(book_types)})


@role_required(["leader"])
def create_book_type(request):
    if request.method == "POST":
        if request.user.is_superuser or request.user.role == "leader":
            data = request.POST.copy()
            KDPBookType.objects.create(type=data['type'], sub_type=data['sub_type'], code=data['code'])
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@role_required(["leader"])
def get_info_book_type(request):
    data = request.GET.copy()
    book_type_id = data["book_type_id"]
    book_type = KDPBookType.objects.filter(id=book_type_id).first()
    if book_type:
        return JsonResponse(
            {
                "id": book_type.id,
                "type": book_type.type,
                "sub_type": book_type.sub_type,
                "code": book_type.code,
            }
        )
    else:
        return JsonResponse({"message": "Book Type Not Found"})


@role_required(["leader"])
def update_book_type(request):
    if request.method == "POST":
        data = request.POST.copy()
        book_type_id = data["id"]
        book_type = KDPBookType.objects.filter(id=book_type_id).first()
        if book_type:
            book_type.type = data["type"]
            book_type.sub_type = data["sub_type"]
            book_type.code = data["code"]
            book_type.save()
            return JsonResponse({"message": "Success"})
        else:
            return JsonResponse({"message": "Book Type Not Found"})


@role_required(["leader"])
def delete_book_type(request):
    if request.method == "POST":
        data = request.POST.copy()
        book_type_id = data["id"]
        book_type = KDPBookType.objects.filter(id=book_type_id).first()
        book_type.delete()
        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Page not found"})


#######################################################
# Authors

@role_required(["leader", "publisher"])
def list_author(request):
    data = request.GET.copy()
    qs = KDPAccount.objects.order_by("-created_at").all()

    _filter = KDPAuthorFilter(request=request, data=data, queryset=qs)
    table = KDPAuthorTable(_filter.qs)
    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=20)

    return render(
        request,
        "kdp/product_publish/author/author.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "table": table,
            "page_obj": None,
        },
    )
