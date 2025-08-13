from slugify import slugify

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django_tables2 import RequestConfig
from django.urls import reverse

from kdp.filters import KDPProductFilter, KDPProductTagFilter, KDPNicheFilter, KDPBookTypeFilter
from kdp.models import (
    KDPProduct, KDPProductTag, KDPTeam, KDPNiche, KDPBookType,
    PRODUCT_AGES, TRADEMARK_LEVEL
)
from kdp.tables import KDPProductTable, KDPProductTagTable, KDPNicheTable, KDPBookTypeTable
from kdp.tasks.product import kdp_product_export_csv_task
from newmoon.decorators import role_required


@role_required(["leader", "rnd", "designer", "indexer", "sub_leader", "publisher"])
def list_kdp_product(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPProduct.objects.order_by("-created_at").select_related('kdp_account', 'book_type', 'niche').prefetch_related('related_users', 'tags').all()
    elif request.user.role == "leader":
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        qs = KDPProduct.objects.filter(kdp_account__team=user_team).order_by("-created_at").select_related('kdp_account', 'book_type', 'niche').prefetch_related('related_users', 'tags').all()
    else:
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        permission_cutoff_date = request.user.permission_cutoff_date
        qs = KDPProduct.objects.filter(kdp_account__team=user_team, publish_date__gte=permission_cutoff_date).order_by("-created_at").select_related('kdp_account', 'book_type', 'niche').prefetch_related('related_users', 'tags').all()
    
    _filter = KDPProductFilter(request=request, data=data, queryset=qs)
    table = KDPProductTable(_filter.qs, request=request)
    obj_sum = _filter.qs.aggregate(total_units=Sum('total_units_sold'))
    
    if not (request.user.is_superuser or request.user.role == "leader"):
        table.exclude = ('kdp_account', 'edit_column')
    
    RequestConfig(request).configure(table)
    table.paginate(page=data.get('page', 1), per_page=30)

    return render(
        request,
        'kdp/product/product.html',
        {
            'filter': _filter,
            'total': _filter.qs.count(),
            'table': table,
            'page_obj': None,
            'total_units_sold': obj_sum.get('total_units', 0),
        },
    )


@login_required
@role_required(["leader", "rnd", "designer", "indexer", "sub_leader", "publisher"])
def bulk_edit_product(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            print(data)
            tag = data['tags_id']
            related_users = data['bulk_users_id']
            bulk_niches = data['bulk_niches']
            bulk_ages = data['bulk_ages']
            bulk_TM_level = data['bulk_TM_level']
            bulk_idea = data['bulk_idea']
            bulk_book_type = data['bulk_book_type']

            if request.user.is_superuser:
                qs = KDPProduct.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                qs = KDPProduct.objects.filter(kdp_account__team=user_team).order_by("-created_at")
            _filter = KDPProductFilter(request=request, data=data, queryset=qs)
            for obj_product in _filter.qs:
                if tag:
                    for _tag in [int(t) for t in tag.split(",")]:
                        obj_product.tags.add(_tag)
                if related_users:
                    for _user in [int(t) for t in related_users.split(",")]:
                        obj_product.related_users.add(_user)
                if bulk_niches:
                    obj_niche = KDPNiche.objects.get(id=bulk_niches)
                    obj_product.niche = obj_niche
                if bulk_ages:
                    obj_product.ages = bulk_ages
                if bulk_TM_level:
                    obj_product.trademark_level = bulk_TM_level
                if bulk_idea:
                    obj_product.idea = bulk_idea
                if bulk_book_type:
                    obj_book_type = KDPBookType.objects.get(id=bulk_book_type)
                    obj_product.book_type = obj_book_type
                obj_product.save()
            return JsonResponse({"message": "success"})
        except:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def bulk_delete_product_tag(request):
    if request.method == "POST":
        data = request.POST.copy()
        delete_tag = data['delete_tag']
        if delete_tag:
            if request.user.is_superuser or request.user.role == "leader":
                qs = KDPProduct.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                qs = KDPProduct.objects.order_by("-created_at").filter(assigned_users=request.user)
            _filter = KDPProductFilter(request=request, data=data, queryset=qs)

            dict_tag = delete_tag.split(',')

            for obj_product in _filter.qs:
                for _tag in dict_tag:
                    obj_product.tags.remove(_tag)
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def get_info_kdp_product(request):
    data = request.GET.copy()
    product_id = data['product_id']
    if product_id:
        obj_product = KDPProduct.objects.filter(id=product_id).first()
        if obj_product.book_type:
            book_type = {'id': obj_product.book_type.id, 'code': obj_product.book_type.code}
        else:
            book_type = {}
        if obj_product.niche:
            niches = {'id': obj_product.niche.id, 'niche': obj_product.niche.niche, 'sub_niche': obj_product.niche.sub_niche}
        else:
            niches = {}

        return JsonResponse({
            "id": obj_product.id,
            "title": obj_product.title,
            "author": obj_product.author,
            "asin": obj_product.asin,
            "tags": list(obj_product.tags.all().values('id', 'name')),
            # "type": obj_product.type if obj_product.type is not None else "",
            "book_type": book_type,
            "niches": niches,
            "ages": {'value': obj_product.ages, 'name': obj_product.get_ages_display()} if obj_product.ages else "",
            "trademark_level": {'value': obj_product.trademark_level, 'name': obj_product.get_trademark_level_display()} if obj_product.trademark_level else "",
            "idea": obj_product.idea if obj_product.idea else "",
            "related_users": list(obj_product.related_users.all().values('id', 'username'))
        })
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
@role_required(["leader", "rnd"])
def update_kdp_product(request):
    if request.method == "POST":
        data = request.POST.copy()
        obj_product = KDPProduct.objects.filter(id=data['id']).first()
        # Handle Tags
        obj_product.tags.clear()
        if data['tags_id']:
            tags = data['tags_id'].split(',')
            for tag in tags:
                obj_product.tags.add(tag)

        # Handle Related User
        obj_product.related_users.clear()
        if data['users_id']:
            users_id = data['users_id'].split(',')
            for user in users_id:
                obj_product.related_users.add(user)

        # Handle Book Type
        if data['book_type']:
            obj_book_type = KDPBookType.objects.get(id=data['book_type'])
            obj_product.book_type = obj_book_type
        # Handle Niches
        if data['niches']:
            obj_niche = KDPNiche.objects.get(id=data['niches'])
            obj_product.niche = obj_niche
        # Handle Ages
        if data['ages']:
            obj_product.ages = str(data['ages']).replace("'", "")
        # Handle Trademark_level
        if data['trademark_level']:
            obj_product.trademark_level = str(data['trademark_level']).replace("'", "")
        # Handle Idea
        if data['idea']:
            obj_product.idea = str(data['idea']).replace("'", "")
        obj_product.save()

        return JsonResponse({"message": "Success"})
    else:
        return JsonResponse({"message": "Page not found"})


@login_required
@role_required(["leader", "rnd", "designer", "sub_leader", "indexer", "publisher"])
def list_product_tag(request):
    data = request.GET.copy()
    if request.user.is_superuser \
            or request.user.role == "leader" \
            or request.user.role == "rnd" \
            or request.user.role == "designer" \
            or request.user.role == "sub_leader" \
            or request.user.role == "publisher":
        qs = KDPProductTag.objects.order_by("-created_at").all()

        _filter = KDPProductTagFilter(request=request, data=data, queryset=qs)
        table = KDPProductTagTable(_filter.qs)
        RequestConfig(request).configure(table)
        table.paginate(page=data.get('page', 1), per_page=20)

        return render(
            request,
            'kdp/product_tag.html',
            {
                'filter': _filter,
                'total': _filter.qs.count(),
                'table': table,
                'page_obj': None,
            },
        )
    return render(request, '404.html')


@login_required
@role_required(["leader"])
def create_product_tag(request):
    if request.method == "POST":
        if request.user.is_superuser or request.user.role == "leader":
            data = request.POST.copy()
            name = data['name']
            description = data['description']
            created_obj = KDPProductTag.objects.create(name=name, slug=slugify(name), description=description)
            return JsonResponse({"message": "success"})
        return JsonResponse({"message": "failed"})
    return JsonResponse({"message": "failed"})


@login_required
def get_all_product_type(request):
    product_type = KDPProduct.objects.values('type').distinct()
    result = []
    if product_type:
        for item in product_type:
            if item['type']:
                result.append({'type': item['type']})
        return JsonResponse({'result': result})
    else:
        return JsonResponse({'result': 'failed'})


@login_required
def add_related_user(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            product_id = data['product_id']
            product = KDPProduct.objects.get(id=product_id)
            product.related_users.add(request.user.id)
            return JsonResponse({'message': 'success'})
        except:
            return JsonResponse({'message': 'failed'})
    else:
        return JsonResponse({'message': 'failed'})


@login_required
def minus_related_user(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            product_id = data['product_id']
            product = KDPProduct.objects.get(id=product_id)
            product.related_users.remove(request.user.id)
            return JsonResponse({'message': 'success'})
        except:
            return JsonResponse({'message': 'failed'})
    else:
        return JsonResponse({'message': 'failed'})


@login_required
def bulk_add_related_user(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            if request.user.is_superuser:
                qs = KDPProduct.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                qs = KDPProduct.objects.filter(kdp_account__team=user_team).order_by("-created_at")
            _filter = KDPProductFilter(request=request, data=data, queryset=qs)
            for obj_product in _filter.qs:
                obj_product.related_users.add(request.user)
            return JsonResponse({"message": "success"})
        except:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({'message': 'failed'})


@login_required
def bulk_minus_related_user(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            if request.user.is_superuser:
                qs = KDPProduct.objects.order_by("-created_at").all()
            else:
                data['user_by'] = request.user.id
                user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
                qs = KDPProduct.objects.filter(kdp_account__team=user_team).order_by("-created_at")
            _filter = KDPProductFilter(request=request, data=data, queryset=qs)
            for obj_product in _filter.qs:
                obj_product.related_users.remove(request.user)
            return JsonResponse({"message": "success"})
        except:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({'message': 'failed'})


@login_required
def get_all_option_product(request):
    try:
        # Option Ages
        option_ages = []
        for item in PRODUCT_AGES:
            option_ages.append({"name": item[1], "value": item[0]})

        # Option Trademark Level
        option_trademark_level = []
        for item in TRADEMARK_LEVEL:
            option_trademark_level.append({"name": item[1], "value": item[0]})

        # Option Niches
        product_niches = KDPNiche.objects.values('id', 'niche', 'sub_niche')
        option_niches = list(product_niches)

        # Option Book Type
        product_book_type = KDPBookType.objects.values('id', 'code')
        option_book_type = list(product_book_type)

        return JsonResponse({'result': {'option_ages': option_ages, 'option_trademark_level': option_trademark_level,
                                        'option_niches': option_niches, 'option_book_type': option_book_type}})
    except:
        return JsonResponse({'result': 'failed'})


@login_required
def get_empty_book_type(request):
    try:
        data = request.GET.copy()
        if request.user.is_superuser:
            qs = KDPProduct.objects.order_by("-created_at").all()
        elif request.user.role == "leader":
            data['user_by'] = request.user.id
            user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
            qs = KDPProduct.objects.filter(kdp_account__team=user_team).order_by("-created_at")
        else: 
            data['user_by'] = request.user.id
            user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
            permission_cutoff_date = request.user.permission_cutoff_date
            qs = KDPProduct.objects.filter(kdp_account__team=user_team, publish_date__gte=permission_cutoff_date).order_by("-created_at")

        _filter = KDPProductFilter(request=request, data=data, queryset=qs)
        list_empty = _filter.qs.filter(book_type__isnull=True)
        return JsonResponse({"result": 1, "empty_book_type": len(list_empty)})
    except:
        return JsonResponse({"result": 0})


@role_required(["leader"])
def kdp_product_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    kdp_product_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse('kdp:list_kdp_product')
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)
