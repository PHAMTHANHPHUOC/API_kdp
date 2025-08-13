import arrow
import csv
import pandas
from django.db.models import Count
from django.http import StreamingHttpResponse

from ..filters import KDPSaleFilter
from ..models import KDPSale, KDPCurrency


class Echo:
    """An object that implements just the write method of the file-like
    interface.
    """

    def write(self, value):
        """Write the value by returning it, instead of storing in a buffer."""
        return value


def export_csv_bank_sale_with_filter(request):
    data = request.GET.copy()
    rows = list()
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer)
    column = ["RANGE DATE ORDER AT", "ACCOUNT", "STATUS", "BANK NUMBER", "PROVIDER", "EMAIL", "CURRENCY",
              "TOTAL SALES", "TOTAL UNIT SOLD", "TOTAL ROYALTY($)"]
    rows.append(column)
    if not data['created_at_after'] and not data['created_at_before']:
        pass
    else:
        order_at_after = dateutil.parser.parse(data['created_at_after'])
        order_at_before = dateutil.parser.parse(data['created_at_before'])
        check_date = order_at_before - order_at_after
        if check_date.days <= 62:
            if request.user.is_superuser:
                qs = KDPSale.objects.order_by("-ordered_at").all()
                _filter = KDPSaleFilter(request=request, data=data, queryset=qs)
                # print(_filter.qs)
                list_sales = handle_sale_csv(_filter.qs)
                # print(list_sales)
                for item in list_sales:
                    row = [f"{order_at_after.strftime('%m/%d/%Y')} - {order_at_before.strftime('%m/%d/%Y')}",
                           item['kdp_account__username'],
                           item['kdp_account__status'],
                           f"'{item['kdp_account__bank_number']}",
                           item['kdp_account__finance_bank__service__provider'],
                           item['kdp_account__finance_bank__service__email'],
                           item['kdp_account__finance_bank__currency'],
                           item[0],
                           item['units_sold'],
                           round(item['total_royalty_USD'], 2)
                           # str(round(item['total_royalty_USD'], 2)).replace('.', ',')
                           ]
                    rows.append(row)

    suffix = "{}".format(arrow.now().format('x'))
    filename = "export_sale_{}.csv".format(suffix)
    response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


def handle_sale_csv(data_query):
    list_currency = {}
    try:
        currencies = KDPSale.objects.values('currency').annotate(total=Count('currency'))
        if currencies:
            for currency in currencies:
                obj_currency = KDPCurrency.objects.filter(currency__icontains=currency['currency']).first()
                list_currency[currency['currency']] = obj_currency.rate
    except Exception as e:
        pass

    list_sale = data_query.values('kdp_account__username', 'units_sold', 'currency', 'royalty',
                                  'kdp_account__status',
                                  'kdp_account__finance_bank__service__provider',
                                  'kdp_account__finance_bank__currency',
                                  'kdp_account__finance_bank__service__email', 'kdp_account__bank_number')
    # print(list_sale)
    for item in list_sale:
        item['total_royalty_USD'] = round(item['royalty'] / list_currency.get(item['currency']), 2)

    df = pandas.DataFrame(list_sale).get(['kdp_account__username', 'kdp_account__finance_bank__service__provider',
                                          'kdp_account__status',
                                          'kdp_account__finance_bank__service__email',
                                          'kdp_account__finance_bank__currency', 'kdp_account__bank_number',
                                          'units_sold', 'total_royalty_USD']).replace({None: ''})

    total = df.groupby(['kdp_account__username','kdp_account__status',
                        'kdp_account__finance_bank__service__provider', 'kdp_account__finance_bank__currency',
                        'kdp_account__finance_bank__service__email', 'kdp_account__bank_number']).sum().reset_index()
    list_sale_counts = pandas.DataFrame(list_sale).get(['kdp_account__username']).value_counts().reset_index()
    result = total.merge(list_sale_counts).to_dict('records')

    return result
