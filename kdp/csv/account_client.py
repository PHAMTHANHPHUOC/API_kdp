from django.contrib.auth.decorators import login_required
from django.db.models import Q

from ..models import KDPAccount, KDPDownloadSaleLog
from ..filters import KDPAccountFilter, KDPManageAccountFilter
from django.http import StreamingHttpResponse
import csv
import arrow
import requests


class Echo:
    """An object that implements just the write method of the file-like
    interface.
    """

    def write(self, value):
        """Write the value by returning it, instead of storing in a buffer."""
        return value


def export_csv_account_client_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPAccount.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)

    _filter = KDPAccountFilter(request=request, data=data, queryset=qs)
    rows = list()
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer)
    column = ["id", "team", "username", "firebase_id", "proxy_ip", "total order" , "tags", "criteria tags", "amazon_id",
              "full_name", "status", "note"]
    rows.append(column)

    for obj_acc in _filter.qs:
        _tags = ",".join([obj_tag.name for obj_tag in obj_acc.tags.all()]) if obj_acc.tags else ""
        _tags_criteria = ",".join([obj_tag.name for obj_tag in obj_acc.criteria_tags.all()]) if obj_acc.criteria_tags else ""
        row = [
            obj_acc.id,
            obj_acc.team,
            obj_acc.username,
            obj_acc.browser.firebase_id,
            obj_acc.browser.proxy_ip,
            obj_acc.total_order,
            _tags,
            _tags_criteria,
            obj_acc.amazon_id,
            obj_acc.full_name,
            obj_acc.status,
            obj_acc.note
        ]
        rows.append(row)

    suffix = "{}".format(arrow.now().format('x'))
    filename = "export_account_{}.csv".format(suffix)
    response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
