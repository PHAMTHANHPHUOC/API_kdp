from django.contrib.auth.decorators import login_required
from django.db.models import Q

from ..models import KDPDownloadSaleLog
from ..filters import KDPDownloadSaleLogFilter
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


@login_required
def export_csv_download_sale_log_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPDownloadSaleLog.objects.order_by("-created_at").all()
        _filter = KDPDownloadSaleLogFilter(request=request, data=data, queryset=qs)
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = ['id', 'created_at', 'team', 'kdp_account_id', 'kdp_account', 'firebase_id', 'tags', 'type', 'log', 'status']
        rows.append(column)

        for obj_sale_log in _filter.qs:
            # Handle tags
            _tags = ''
            try:
                tags = obj_sale_log.kdp_account.tags.values('name')
            except:
                tags = None
            if tags:
                for tag in tags:
                    _tags += tag['name'] + ','
            try:
                firebase_id = obj_sale_log.kdp_account.browser.firebase_id
            except:
                firebase_id = ''
            try:
                account_id = obj_sale_log.kdp_account.id
            except:
                account_id = ''
            try:
                username = obj_sale_log.kdp_account.username
            except:
                username = ''
            try:
                team = obj_sale_log.kdp_account.team
            except:
                team = ''
            try:
                status = obj_sale_log.kdp_account.status
            except:
                status = ''
            row = [obj_sale_log.id,
                   obj_sale_log.created_at.strftime("%d-%m-%Y, %H:%M:%S"),
                   team,
                   account_id,
                   username,
                   firebase_id,
                   _tags.rstrip(','),
                   obj_sale_log.type,
                   obj_sale_log.log,
                   status
                   ]
            rows.append(row)
        suffix = arrow.now().format("DD_MM")
        filename = "export_download_sale_log_{}.csv".format(suffix)
        response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
