import pandas
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Q
from django.http import JsonResponse
from django.urls import reverse
from django.shortcuts import render, redirect
from django_tables2 import RequestConfig

from kdp.filters import KDPSaleFilter
from kdp.models import KDPSale, KDPCurrency
from kdp.tables import KDPSaleTable, KDPSaleRnDTable
from kdp.tasks.sales import kdp_sales_sales_export_csv_task
from newmoon.decorators import role_required, superuser_required
from ..csv.sales import (
    export_csv_product_sale_with_filter as csv_export_product_sale_with_filter,
)
from ..tasks.kdp_chart import get_currency_model
from ..csv.receiving_bank_sale import (
    export_csv_bank_sale_with_filter as csv_export_bank_sale_with_filter,
)


@login_required
@role_required(["leader", "rnd", "designer", "indexer", "sub_leader"])
def list_kdp_sale(request):
    data = request.GET.copy()

    if request.user.is_superuser:
        qs = (
            KDPSale.objects.order_by("-created_at")
            .select_related("kdp_account", "kdp_product_publish", "kdp_account__team")
            .prefetch_related("kdp_product_publish__related_users", "kdp_account__tags")
            .all()
        )
    elif request.user.role == "leader":
        data["user_by"] = request.user.id
        qs = (
            KDPSale.objects.select_related(
                "kdp_account", "kdp_product_publish", "kdp_account__team"
            )
            .prefetch_related("kdp_product_publish__related_users", "kdp_account__tags")
            .filter(
                Q(kdp_product_publish__related_users=request.user)
                | Q(kdp_account__team__leader=request.user)
            )
            .order_by("-created_at")
        )
    else:
        data["user_by"] = request.user.id
        permission_cutoff_date = request.user.permission_cutoff_date
        qs = (
            KDPSale.objects.select_related(
                "kdp_account", "kdp_product_publish", "kdp_account__team"
            )
            .prefetch_related("kdp_product_publish__related_users", "kdp_account__tags")
            .filter(
                kdp_product_publish__related_users=request.user,
                kdp_product_publish__publish_date__gte=permission_cutoff_date,
            )
            .order_by("-created_at")
        )

    _filter = KDPSaleFilter(request=request, data=data, queryset=qs)
    if request.user.is_superuser or request.user.role == "leader":
        table = KDPSaleTable(_filter.qs.order_by("-ordered_at"))
    else:
        table = KDPSaleRnDTable(_filter.qs.order_by("-ordered_at"))
    obj_sum = _filter.qs.aggregate(total_units_sold=Sum("units_sold"))

    if not (request.user.is_superuser or request.user.role == "leader"):
        table.exclude = ("kdp_account", "kdp_account__team", "edit_column")

    RequestConfig(request).configure(table)
    table.paginate(page=data.get("page", 1), per_page=30)

    return render(
        request,
        "kdp/sale/sale.html",
        {
            "filter": _filter,
            "total": _filter.qs.count(),
            "total_units_sold": obj_sum.get("total_units_sold", 0),
            "table": table,
            "page_obj": None,
        },
    )


@login_required
@role_required(["leader"])
def cal_kdp_sale(request):
    if request.method == "POST":
        data = request.POST.copy()
        base_queryset = (
            KDPSale.objects.select_related(
                "kdp_account",
                "kdp_account__team",
                "kdp_product_publish",
                "kdp_product_publish__book_type",
            )
            .prefetch_related(
                "kdp_account__assigned_users",
                "kdp_product_publish__related_users",
            )
            .order_by("-created_at")
        )

        if request.user.is_superuser:
            qs = base_queryset.all()
        elif request.user.role == "leader":
            data["user_by"] = request.user.id
            qs = base_queryset.filter(
                Q(kdp_product_publish__related_users=request.user)
                | Q(kdp_account__team__leader=request.user)
            )
        else:
            data["user_by"] = request.user.id
            permission_cutoff_date = request.user.permission_cutoff_date
            qs = base_queryset.filter(
                kdp_product_publish__related_users=request.user,
                kdp_product_publish__publish_date__gte=permission_cutoff_date,
            )

        _filter = KDPSaleFilter(request=request, data=data, queryset=qs)

        sales_filter = _filter.qs.values("currency", "royalty")
        _total_royalty_filter = 0
        list_currency = get_currency_model(KDPSale)
        if sales_filter:
            df = pandas.DataFrame(sales_filter).get(["currency", "royalty"])
            total = df.groupby("currency").sum().reset_index()
            products_list = total.values.tolist()

            for item in products_list:
                _total_royalty_filter += item[1] / list_currency.get(item[0])

        list_sale_live = _filter.qs.filter(kdp_account__status="active").values(
            "units_sold", "currency", "royalty"
        )
        unit_live = 0
        royal_live = 0
        unit_die = 0
        royal_die = 0
        if list_sale_live:
            for item in list_sale_live:
                item["total_royalty_USD"] = round(
                    item["royalty"] / list_currency.get(item["currency"]), 2
                )
            df_live = (
                pandas.DataFrame(list_sale_live)
                .get(["units_sold", "total_royalty_USD"])
                .sum()
                .reset_index()
                .to_dict("records")
            )
            unit_live = df_live[0][0]
            royal_live = round(df_live[1][0], 2)

        list_sale_die = _filter.qs.exclude(kdp_account__status="active").values(
            "units_sold", "currency", "royalty"
        )
        if list_sale_die:
            for item in list_sale_die:
                item["total_royalty_USD"] = round(
                    item["royalty"] / list_currency.get(item["currency"]), 2
                )
            df_die = (
                pandas.DataFrame(list_sale_die)
                .get(["units_sold", "total_royalty_USD"])
                .sum()
                .reset_index()
                .to_dict("records")
            )
            unit_die = df_die[0][0]
            royal_die = round(df_die[1][0], 2)

        us_total_sales = _filter.qs.filter(marketplace="Amazon.com").count()
        uk_total_sales = _filter.qs.filter(marketplace="Amazon.co.uk").count()
        ca_total_sales = _filter.qs.filter(marketplace="Amazon.ca").count()
        de_total_sales = _filter.qs.filter(marketplace="Amazon.de").count()
        fr_total_sales = _filter.qs.filter(marketplace="Amazon.fr").count()
        jp_total_sales = _filter.qs.filter(marketplace="Amazon.co.jp").count()

        return JsonResponse(
            {
                "total_royalty_filter": round(_total_royalty_filter, 2),
                "royalty_live": royal_live,
                "units_sold_live": unit_live,
                "royalty_die": royal_die,
                "units_sold_die": unit_die,
                "us_total_sales": us_total_sales,
                "uk_total_sales": uk_total_sales,
                "ca_total_sales": ca_total_sales,
                "de_total_sales": de_total_sales,
                "fr_total_sales": fr_total_sales,
                "jp_total_sales": jp_total_sales,
            }
        )
    else:
        return JsonResponse({"message": "failed"})


@login_required
def cal_all_kdp_sale(request):
    _total_listing_price = 0
    _total_royalty = 0
    total_sales = KDPSale.objects.all().count()
    if request.user.is_superuser:
        total_currency = KDPSale.objects.values("currency").annotate(
            total_listing_price=Sum("listing_price"), total_royalty=Sum("royalty")
        )

        for item in total_currency:
            rate = (
                KDPCurrency.objects.filter(currency__icontains=item["currency"])
                .first()
                .rate
            )
            _total_listing_price += item["total_listing_price"] / rate
            _total_royalty += item["total_royalty"] / rate

    return JsonResponse(
        {
            "total": total_sales,
            "total_listing_price": round(_total_listing_price, 2),
            "total_royalty": round(_total_royalty, 2),
        }
    )


@login_required
def cal_table_product_general(request):
    if request.method == "POST":
        data = request.POST.copy()
        is_run = False
        for key, value in data.items():
            if value and not key == "csrfmiddlewaretoken":
                is_run = True
                break

        if is_run:
            if request.user.is_superuser:
                qs = KDPSale.objects.order_by("-ordered_at").all()
            else:
                data["user_by"] = request.user.id
                qs = KDPSale.objects.filter(
                    Q(kdp_product_publish__related_users=request.user)
                    | Q(kdp_account__team__leader=request.user)
                ).order_by("-ordered_at")

            _filter = KDPSaleFilter(request=request, data=data, queryset=qs)
            list_product = _filter.qs.values(
                "kdp_product_publish__image_url",
                "kdp_product_publish__title",
                "kdp_product_publish__author",
                "kdp_product_publish__asin",
            ).annotate(total=Sum("units_sold"))

            df = pandas.DataFrame(list_product)
            total = (
                df.groupby(
                    [
                        "kdp_product_publish__image_url",
                        "kdp_product_publish__title",
                        "kdp_product_publish__author",
                        "kdp_product_publish__asin",
                    ]
                )
                .sum()
                .reset_index()
            )
            products_list = total.to_dict("records")
            for item in products_list:
                for key, value in item.items():
                    if key == "kdp_product_publish__image_url":
                        item[key] = str(value).replace("http", "https")

            return JsonResponse({"result": list(products_list)})

    return JsonResponse({"message": "Failed"})


@login_required
def add_related_user_sale(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            sale_id = data["sale_id"]
            obj_sale = KDPSale.objects.get(id=sale_id)
            obj_sale.kdp_product_publish.related_users.add(request.user.id)
            return JsonResponse({"message": "success"})
        except:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
def minus_related_user_sale(request):
    if request.method == "POST":
        try:
            data = request.POST.copy()
            sale_id = data["sale_id"]
            obj_sale = KDPSale.objects.get(id=sale_id)
            obj_sale.kdp_product_publish.related_users.remove(request.user.id)
            return JsonResponse({"message": "success"})
        except:
            return JsonResponse({"message": "failed"})
    else:
        return JsonResponse({"message": "failed"})


@login_required
@role_required(["leader"])
def kdp_sales_sales_export_csv_view(request):
    data = request.GET.copy()
    messages.success(request, "Se thong bao completed thong qua Notification Telegram")
    kdp_sales_sales_export_csv_task.delay(request_user_id=request.user.id, data=data)
    base_url = reverse("kdp:list_kdp_sale")
    query_string = data.urlencode()
    url = f"{base_url}?{query_string}"
    return redirect(url)


@login_required
@role_required(["leader"])
def export_csv_product_sale_with_filter(request):
    return csv_export_product_sale_with_filter(request=request)


@superuser_required
def export_csv_bank_sale_with_filter(request):
    return csv_export_bank_sale_with_filter(request=request)
