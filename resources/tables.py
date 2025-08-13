from urllib.parse import urlencode

from django.urls import reverse
from django.utils.safestring import mark_safe
from django_tables2 import tables, Column
from .models import ProxyService, MailService, InfoService, Supplier


class ProxyServiceTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit')

    class Meta:
        model = ProxyService
        fields = (
            "id", "ip", "port", "total_kdp_account", "username", "password", "city", "region", "country", "timezone", "note",
            "supplier", "status", "edit_column")

    def render_ip(self, record, value):
        txt_class = "class='text-danger'" if record.status != "live" else ""
        copy_data = f"{record.ip}:{record.port}:{record.username}:{record.password}"
        html = f"""
        <span {txt_class}>{record.type} | {record.ip}</span>
        <a class="btn btn-sm btn-copy btn-icon-only ml-2" 
        @click="copyToClipboard('{copy_data}')" title="Copy proxy details">
            <i class="fas fa-copy"></i>
        </a>
        """
        return mark_safe(html)

    def render_total_kdp_account(self, record, value):
        html = ''
        base_url = reverse('kdp:list_manage_account')
        query_string = urlencode({'list_ip': record.ip, 'proxy_port': record.port})
        url_customer_care = f"{base_url}?{query_string}"
        html += f"<a href='{url_customer_care}' target='_blank'>{value}</a>"
        return mark_safe(html)

    def render_status(self, value, record):
        html = ''
        if record.status == "die":
            html = '<span class="text-danger"><i class="fa fa-circle"></i></span>'
        elif record.status == "live":
            html = '<span class="text-success"><i class="fa fa-circle"></i></span>'
        return mark_safe(html)

    def render_edit_column(self, value, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                    @click="openEditProxyModal(\'{record.id}\')" > \
                        <i class="fa fa-fw fa-pencil-alt"></i> \
                    </a> ' \
                f'<a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                    @click="deleteProxy(\'{record.id}\', \'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return mark_safe(html)


class MailServiceTable(tables.Table):
    username = Column(verbose_name="Email")
    total_units_sold = Column(empty_values=(), verbose_name="Total Units Sold")

    class Meta:
        model = MailService
        fields = (
            "id", "type", "username", "password", "recovery", "mail_2fa", "team", "note", "supplier", "kdp_account", "status", "scan_status", "total_units_sold"
        )

    def render_username(self, record, value):
        txt_class = "class='text-danger'" if record.status.lower() == "die" else ""
        html = f"<span {txt_class}>{value}</span>"
        return mark_safe(html)

    def render_kdp_account(self, record, value):
        country = record.kdp_account.country if record.kdp_account and record.kdp_account.country is not None else "-"
        state = record.kdp_account.state if record.kdp_account and record.kdp_account.state else "-"
        html = (
            f"<span>{value}</span>"
            f"<br><span class=>Country: {country} | State: {state} </span><br> " if value else ""
        )
        return mark_safe(html)

    def render_status(self, value, record):
        html = ''
        if record.status.lower() == "die":
            html = '<span class="text-danger"><i class="fa fa-circle"></i></span>'
        elif record.status.lower() == "live":
            html = '<span class="text-success"><i class="fa fa-circle"></i></span>'
        elif record.status.lower() == "verifying":
            html = '<span class="text-warning"><i class="fa fa-circle"></i></span>'
        else:
            html = '<span class="text-secondary"><i class="fa fa-circle"></i></span>'
        return mark_safe(html)

    def render_total_units_sold(self, record):
        if record.kdp_account:
            all_time = record.kdp_account.total_units_sold_all_time
            last_3m = record.kdp_account.total_units_sold_3m
            last_6m = record.kdp_account.total_units_sold_6m
            last_12m = record.kdp_account.total_units_sold_12m

            html = f"""
            <div class="card-body p-2">
                <div class="mb-2"><small>All Time: <span class="text-primary">{all_time}</span></small></div>
                <div class="mb-2"><small>Last 3 months: <span class="text-info">{last_3m}</span></small></div>
                <div class="mb-2"><small>Last 6 months: <span class="text-warning">{last_6m}</span></small></div>
                <div class="mb-2"><small>Last 12 months: <span class="text-success">{last_12m}</span></small></div>
            </div>
            """
            return mark_safe(html)
        return "-"

    def render_count(self, value, record):
        html = f'<span class="small"><b class="text-success">Products:</b><b> {record.kdpproductpublish_count}</b></span><br>'
        return mark_safe(html)


class InfoServiceTable(tables.Table):
    class Meta:
        model = InfoService
        fields = ("id", "name", "city", "address", "state", "zipcode", "ssn", "phone", "dob", "note", "supplier")


class SupplierTable(tables.Table):
    class Meta:
        model = Supplier
        fields = ("id", "name", "phone", "address", "note")


class MailServicePublisherTable(tables.Table):
    class Meta:
        model = MailService
        fields = (
            "id", "type", "username", "kdp_account__team", "note", "kdp_account", "status")

    def render_username(self, record, value):
        txt_class = "class='text-danger'" if record.status != "live" else ""
        html = f"<span {txt_class}>{value}</span>"
        return mark_safe(html)

    def render_status(self, value, record):
        html = ''
        if record.status == "die":
            html = '<span class="text-danger"><i class="fa fa-circle"></i></span>'
        elif record.status == "live":
            html = '<span class="text-success"><i class="fa fa-circle"></i></span>'
        else:
            html = '<span class="text-warning"><i class="fa fa-circle"></i></span>'
        return mark_safe(html)
