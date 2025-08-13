from django.contrib.auth.decorators import login_required
from django.db.models import Q

from ..models import FingerBrowser
from ..filters import FingerBrowserFilter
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


def csv_export_browser_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = FingerBrowser.objects.order_by("-created_at").all()
    else:
        data['user_by'] = request.user.id
        qs = FingerBrowser.objects.order_by("-created_at").filter(assigned_users=request.user)
    _filter = FingerBrowserFilter(request=request, data=data, queryset=qs)

    rows = list()
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer)
    column = ['eoffice_id', 'firebase_id', 'profile_name', 'proxy_type', 'proxy_ip', 'proxy_port', 'proxy_user', 'proxy_pass', 'browser_type', 'webgl', 'note', 'tags']
    rows.append(column)

    for obj_browser in _filter.qs:
        _tags = ",".join([obj_tag.name for obj_tag in obj_browser.tags.all()]) if obj_browser.tags else ""
        row = [obj_browser.id, obj_browser.firebase_id, obj_browser.profile_name, obj_browser.proxy_type, obj_browser.proxy_ip, obj_browser.proxy_port, obj_browser.proxy_user, obj_browser.proxy_pass, obj_browser.browser_type, obj_browser.webgl, obj_browser.note, _tags.rstrip(',')]
        rows.append(row)

    suffix = "{}".format(arrow.now().format('x'))
    filename = "export_browser_{}.csv".format(suffix)
    response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
