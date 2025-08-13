from django.contrib.auth.decorators import login_required
from django.db.models import Q

from ..models import KDPPayment
from ..filters import KDPPaymentFilter
from django.http import StreamingHttpResponse
import csv
import arrow


class Echo:
    """An object that implements just the write method of the file-like
    interface.
    """

    def write(self, value):
        """Write the value by returning it, instead of storing in a buffer."""
        return value


def csv_export_csv_payment_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPPayment.objects.order_by("-created_at").all()
        _filter = KDPPaymentFilter(request=request, data=data, queryset=qs)
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = ["Sales Period - Start Date", "Sales Period - End Date", "Marketplace", "Payment Number", "Detail",
                  "Date", "Payment Method", "Currency", "Accrued Royalty", "Tax Withholding", "Adjustments",
                  "Net Earnings", "Source", "FX Rate", "Currency", "Payout Amount", "Payment Status", "Account ID",
                  "Account Name", "Team", "BankNumber", "Provider", "Email"]
        rows.append(column)

        for obj_payment in _filter.qs:
            try:
                team = obj_payment.kdp_account.team
            except:
                team = ''

            try:
                finance = obj_payment.kdp_account.finance_bank
                provider = finance.service.provider
                email = finance.service.email
            except:
                provider = ""
                email = ""

            row = [arrow.get(obj_payment.sale_period_start).format("YYYY-MM-DD"),
                   arrow.get(obj_payment.sale_period_end).format("YYYY-MM-DD"),
                   obj_payment.marketplace,
                   f"'{obj_payment.payment_number}",
                   "",
                   arrow.get(obj_payment.payment_date).format("YYYY-MM-DD"),
                   obj_payment.method,
                   obj_payment.currency,
                   obj_payment.accrued_royalty,
                   obj_payment.tax,
                   obj_payment.adjustments,
                   obj_payment.net_earnings,
                   "" if obj_payment.source == "nan" else obj_payment.source,
                   "" if obj_payment.fx_rate == "nan" else obj_payment.fx_rate,
                   obj_payment.currency_rate,
                   obj_payment.payout_amount,
                   obj_payment.status,
                   obj_payment.kdp_account.id if obj_payment.kdp_account else "",
                   obj_payment.kdp_account.username if obj_payment.kdp_account else "",
                   team,
                   f"'{obj_payment.kdp_account.bank_number}" if obj_payment.kdp_account else "",
                   provider,
                   email,
                   ]
            rows.append(row)
        suffix = "{}".format(arrow.now().format('x'))
        filename = "export_payment_{}.csv".format(suffix)
        response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
