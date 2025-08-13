import csv

import arrow
import pandas as pd

from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.http import StreamingHttpResponse

from ..filters import KDPSaleFilter
from ..models import KDPCurrency, KDPSale, KDPTeam

User = get_user_model()

class Echo:
    """An object that implements just the write method of the file-like
    interface.
    """

    def write(self, value):
        """Write the value by returning it, instead of storing in a buffer."""
        return value


def export_csv_product_sale_with_filter(request):
    data = request.GET.copy()
    rows = list()
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer)
    column = [
        "ASIN", 
        "MARKETPLACE",
        "TOTAL SALES",
        "TOTAL UNIT SOLD",
        "TOTAL ROYALTY($)",
        "ISBN", 
        "TITLE",
        "BOOK TYPE", 
        "PUBLISH DATE", 
        "ACCOUNT",
        "ORDER DATE",
    ]
    rows.append(column)
    if request.user.is_superuser:
        qs = KDPSale.objects.order_by("-ordered_at").all()
    else:
        data['user_by'] = request.user.id
        user_team = KDPTeam.objects.filter(Q(leader=request.user) | Q(assigned_users=request.user)).first()
        qs = KDPSale.objects.filter(kdp_account__team=user_team).order_by("-ordered_at")

    _filter = KDPSaleFilter(request=request, data=data, queryset=qs)

    if len(_filter.qs) <= 15000:
        product_sales_list = _handle_product_sale_csv(_filter.qs)

        for item in product_sales_list:
            row = [
                item["kdp_product_publish__asin"],
                item["marketplace"],
                item["size"],  # item['count'] if pandas 2 or higher
                item["units_sold"],
                str(round(item["total_royalty_USD"], 2)).replace(".", ","),
                f"'{item['kdp_product_publish__isbn']}",
                str(item["kdp_product_publish__title"]),
                item["kdp_product_publish__book_type__type"],
                item["kdp_product_publish__publish_date"],
                item["kdp_account__username"],
                item["ordered_at"],
            ]
            rows.append(row)

    suffix = "{}".format(arrow.now().format('x'))
    filename = "export_product_sale_{}.csv".format(suffix)
    response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def _handle_product_sale_csv(queryset):
    currency_list = {}
    try:
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        if currencies:
            for currency in currencies:
                obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
                currency_list[currency['currency']] = obj_currency.rate
    except Exception as e:
        pass

    sales_list = queryset.values(
        "kdp_product_publish__title",
        "kdp_product_publish__asin",
        "marketplace",
        "kdp_product_publish__isbn",
        "kdp_account__username",
        "ordered_at",
        "kdp_product_publish__book_type__type",
        "kdp_product_publish__publish_date",
        "units_sold",
        "currency",
        "royalty",
    )

    for item in sales_list:
        item['total_royalty_USD'] = round(item['royalty'] / currency_list.get(item['currency']), 2)
        if not item["kdp_product_publish__publish_date"]:
            item["kdp_product_publish__publish_date"] = ""

    df = pd.DataFrame(sales_list)

    group_by_asin_by_mkp = df.groupby(
        ["kdp_product_publish__asin", "marketplace"],
        as_index=False,  # if updating to pandas 2 or higher, remove this flag
    )

    # Extract the count column of asin, grouped by asin then marketplace, into a dataframe
    total_sales_df_by_asin_by_mkp = (
        group_by_asin_by_mkp["kdp_product_publish__asin"]
        .size()
        .reset_index()
        .get(["size"])
    )

    # Have to add back the additional columns
    # Because groupby() will leave out columns unrelated to grouping
    group_by_asin_by_mkp_with_additional_columns = df.groupby(
        ["kdp_product_publish__asin", "marketplace"]
    ).agg(
        {
            "kdp_product_publish__title": "first",
            "kdp_account__username": "first",
            "kdp_product_publish__isbn": "first",
            "kdp_product_publish__publish_date": "first",
            "units_sold": "first",
            "currency": "first",
            "royalty": "first",
            "total_royalty_USD": "first",
            "ordered_at": "first",
            "kdp_product_publish__book_type__type": "first",
        }
    )
    df_grouped_by_asin_by_mkp = group_by_asin_by_mkp_with_additional_columns.reset_index()

    product_sales_list = pd.concat([df_grouped_by_asin_by_mkp, total_sales_df_by_asin_by_mkp], axis=1).to_dict('records')

    return product_sales_list
