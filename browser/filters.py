import operator
from functools import reduce

from django_filters import FilterSet, DateTimeFromToRangeFilter
from .models import FingerBrowser, BrowserTag
import django_filters
from django.db.models import Q, Count, Exists, OuterRef
from users.models import User
import arrow
from django.conf import settings


class FingerBrowserFilter(FilterSet):
    profile_name = django_filters.CharFilter(field_name="profile_name", lookup_expr="icontains", label="Profile name")
    webgl = django_filters.CharFilter(field_name="webgl", lookup_expr="icontains", label="Webgl")
    proxy_ip = django_filters.CharFilter(field_name="proxy_ip", lookup_expr="icontains", label="Proxy IP")
    firebase_id = django_filters.CharFilter(field_name="firebase_id", lookup_expr="icontains", label="Firebase ID")
    tags = django_filters.CharFilter(field_name="tags", label="Tags", method="filter_tags")
    assign = django_filters.CharFilter(field_name="user", label="Assigned user", method="filter_assign")
    created_at = DateTimeFromToRangeFilter(field_name="created_at", label="Create at", method="filter_created_at")
    note = django_filters.CharFilter(field_name="note", lookup_expr="icontains", label="Note")
    list_profile_name = django_filters.CharFilter(label="List Profile Name", method="filter_list_profile_name")
    list_firebase_id = django_filters.CharFilter(label="List Firebase ID", method="filter_list_firebase_id")
    list_id_of_id = django_filters.CharFilter(label="List ID", method="filter_list_id_of_id")
    list_proxy_ip = django_filters.CharFilter(label="List Proxy IP", method="filter_list_proxy_ip")

    class Meta:
        model = FingerBrowser
        fields = (
            'id', 'firebase_id', 'profile_name', 'tags', 'proxy_ip', 'proxy_port', 'browser_type', 'proxy_type',
            'webgl',
            'created_at', 'assign', 'note', 'list_id_of_id', 'list_profile_name', 'list_proxy_ip', 'list_firebase_id')

    def filter_tags(self, queryset, name, value):
        # list_tags = value.strip(",").split(',')
        # for name in list_tags:
        #     queryset = queryset.filter(tags__name=name)
        # return queryset
        list_tags = value.strip(",").split(',')
        is_check = list_tags.pop()
        print(is_check)
        if is_check == 'true':
            return queryset.filter(reduce(operator.or_, (Q(tags__name=x) for x in list_tags))).distinct()
        else:
            for name in list_tags:
                queryset = queryset.filter(tags__name=name)
            return queryset

    def filter_assign(self, queryset, name, value):
        return queryset.filter(assigned_users__username=value)

    def filter_created_at(self, queryset, name, value):
        start = arrow.get(value.start).replace(hour=0, minute=0, second=0, tzinfo='Asia/Ho_Chi_Minh')
        stop = arrow.get(value.stop).replace(hour=23, minute=59, second=59, tzinfo='Asia/Ho_Chi_Minh')

        start = start.to(settings.TIME_ZONE).datetime
        stop = stop.to(settings.TIME_ZONE).datetime

        return queryset.filter(Q(created_at__gte=start, created_at__lte=stop))

    def filter_list_profile_name(self, queryset, name, value):
        list_profile_name = value.strip().split(',')
        return queryset.filter(Q(profile_name__in=list_profile_name))

    def filter_list_firebase_id(self, queryset, name, value):
        list_firebase_id = value.strip().split(',')
        return queryset.filter(Q(firebase_id__in=list_firebase_id))

    def filter_list_id_of_id(self, queryset, name, value):
        list_id_of_id = value.strip().split(',')
        res = []
        for i in list_id_of_id:
            if i:
                res.append(i)
        return queryset.filter(Q(id__in=res))

    def filter_list_proxy_ip(self, queryset, name, value):
        list_proxy_ip = value.strip().split(',')
        return queryset.filter(Q(proxy_ip__in=list_proxy_ip))
