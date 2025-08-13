from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django_tables2 import RequestConfig

from kdp.models import KDPAccount


# @login_required
# def table_status_activity(request):
#     data = request.GET.copy()
#     if request.user.is_superuser:
#         qs = KDPAccount.objects.order_by("-created_at").all()
#     else:
#         data['user_by'] = request.user.id
#         qs = KDPAccount.objects.order_by("-created_at").filter(assigned_users=request.user)
#     _filter = KDPAccountActivityStatusFilter(request=request, data=data, queryset=qs)
#     table = KDPAccountActivityStatusTable(_filter.qs)
#     RequestConfig(request).configure(table)
#     table.paginate(page=data.get('page', 1), per_page=30)
#     return render(
#         request,
#         'kdp/accounts/activity_status.html',
#         {
#             'filter': _filter,
#             'total': _filter.qs.count(),
#             'table': table,
#             'page_obj': None,
#         },
#     )