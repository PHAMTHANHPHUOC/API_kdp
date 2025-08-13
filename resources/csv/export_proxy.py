from ..models import ProxyService
from ..filters import ProxyServiceFilter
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


def export_csv_proxy_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = ProxyService.objects.order_by("-created_at").all()

        _filter = ProxyServiceFilter(request=request, data=data, queryset=qs)
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = [
            "id",
            "ip",
            "port",
            "username",
            "password",
            "country",
            "region",
            "city",
            "timezone",
            "type",
            "note",
            "total_kdp_account",
            "status",
            "supplier",
        ]
        rows.append(column)

        for obj_proxy in _filter.qs:
            row = [
                obj_proxy.id,
                obj_proxy.ip,
                obj_proxy.port,
                obj_proxy.username,
                obj_proxy.password,
                obj_proxy.country,
                obj_proxy.region,
                obj_proxy.city,
                obj_proxy.timezone,
                obj_proxy.type,
                obj_proxy.note if obj_proxy.note else "",
                obj_proxy.total_kdp_account,
                obj_proxy.status,
                obj_proxy.supplier if obj_proxy.supplier else "",
            ]
            rows.append(row)

        suffix = "{}".format(arrow.now().format('x'))
        filename = "export_proxy_{}.csv".format(suffix)
        response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    else:
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = ["created_at", "ip", "port", "username", "password", "state", "country", "type", "note",
                  "total_kdp_account", "status", "supplier"]
        rows.append(column)
        rows.append(['', '', '', '', '', '', '', '', '', '', '', ''])
