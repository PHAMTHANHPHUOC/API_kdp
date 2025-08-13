from ..models import KDPAccountHistory, KDPAccount
from ..filters import KDPAccountHistoryFilter, KDPAccountHistoryPublicFilter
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


def export_csv_account_history_with_filter(request):
    data = request.GET.copy()
    if request.user.is_superuser:
        qs = KDPAccountHistory.objects.order_by("-created_at").all()

        _filter = KDPAccountHistoryFilter(request=request, data=data, queryset=qs)
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = ["created_at", "action", "edited_by", "type", "account_id", "account_kdp", "team", "value_old", "value_new"]
        rows.append(column)

        for obj_acc_his in _filter.qs:
            id_acc = obj_acc_his.account_kdp.split('-')[0]
            try:
                obj_acc = KDPAccount.objects.get(id=id_acc)
                username = obj_acc.username
                if obj_acc.team is None:
                    team = ''
                else:
                    team = obj_acc.team.name
            except:
                username = obj_acc_his.account_kdp
                team = ''
            if obj_acc_his.type == 'change_banknumber':
                value_old = f"'{obj_acc_his.value_old}"
                value_new = f"'{obj_acc_his.value_new}"
            else:
                value_old = obj_acc_his.value_old
                value_new = obj_acc_his.value_new
            row = [
                obj_acc_his.created_at.strftime('%m-%d-%Y'),
                obj_acc_his.action,
                obj_acc_his.edited_by.username,
                obj_acc_his.type,
                id_acc,
                username,
                team,
                value_old,
                value_new,
            ]
            rows.append(row)

        suffix = "{}".format(arrow.now().format('x'))
        filename = "export_account_history_{}.csv".format(suffix)
        response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
    else:
        rows = list()
        pseudo_buffer = Echo()
        writer = csv.writer(pseudo_buffer)
        column = ["id", "created_at", "action", "edited_by", "type", "account_kdp", "team", "value_old", "value_new"]
        rows.append(column)
        rows.append(['', '', '', '', '', '', '', '', ''])


def export_csv_account_history_public_with_filter(request):
    data = request.GET.copy()
    qs = KDPAccountHistory.objects.filter(type='change_username').order_by("-created_at").all()

    _filter = KDPAccountHistoryPublicFilter(request=request, data=data, queryset=qs)
    rows = list()
    pseudo_buffer = Echo()
    writer = csv.writer(pseudo_buffer)
    column = ["created_at", "action", "type", "account_kdp", "value_old", "value_new"]
    rows.append(column)

    for obj_acc_his in _filter.qs:
        value_old = obj_acc_his.value_old
        value_new = obj_acc_his.value_new
        row = [
            obj_acc_his.created_at.strftime('%m-%d-%Y'),
            obj_acc_his.action,
            obj_acc_his.type,
            obj_acc_his.account_kdp,
            value_old,
            value_new,
        ]
        rows.append(row)

    suffix = "{}".format(arrow.now().format('x'))
    filename = "export_account_history_{}.csv".format(suffix)
    response = StreamingHttpResponse((writer.writerow(row) for row in rows), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response
