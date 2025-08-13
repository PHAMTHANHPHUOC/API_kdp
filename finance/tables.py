from django_tables2 import tables, Column
from .models import FService, Transaction, ReceivingBank, TransactionUpload
from django.utils.html import mark_safe, format_html
from newmoon.utils import human_readable_size
from django.urls import reverse
from urllib.parse import urlencode


class ServiceTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)

    class Meta:
        model = FService
        fields = ('id', 'email', 'name', 'used_by', 'status', 'edit_column')

    def render_email(self, value, record):
        html = ''
        if record.provider == "pingpong":
            html = f'[<span style = "color: rgba(0, 122, 255, 1)">{record.provider}</span>] {record.email}'
        elif record.provider == "payoneer":
            html = f'[<span style = "color: rgba(255,105,0,1)">{record.provider}</span>] {record.email}'
        elif record.provider == "lian_lian":
            html = f'[<span style = "color: rgba(82, 213, 85, 0.8)">{record.provider}</span>] {record.email}'
        else:
            html = f'[<span variant="info">{record.provider}</span>] {record.email}'
        return mark_safe(html)

    def render_status(self, value, record):
        if record.status == "active":
            return mark_safe('<span class="text-success"><i class="fa fa-circle"></a></span>')
        elif record.status == "suspend":
            return mark_safe('<span class="text-danger"><i class="fa fa-circle"></a></span>')
        else:
            return mark_safe('<span class="text-secondary"><i class="fa fa-circle"></a></span>')

    def render_edit_column(self, value, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="/finance/services/update/{record.id}" class="btn btn-sm btn-pencil btn-icon-only" \
                                    > \
                                        <i class="fa fa-fw fa-pencil-alt"></i> \
                                    </a></div'
        return format_html(html)


class TransactionTable(tables.Table):
    action_column = Column(empty_values=(), verbose_name='Action', attrs={"td": {"style": "width:100px;"}},
                           orderable=False)

    class Meta:
        model = Transaction
        fields = ('id', 'code', 'description', 'bank', 'amount', 'currency', 'service', 'received_at', 'status', 'type',
                  'kdp_account', 'kdp_account.team', 'action_column')

    def render_action_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                    @click="openModalSearch(\'{record.id}\',\'{record.bank}\',\'{record.amount}\',\'{record.received_at}\',\'{record.currency}\')" > \
                    <i class="fa fa-search"></i></a>'
        html += "</div>"
        return format_html(html)

    def render_type(self, value, record):
        html = ""
        if record.type == "unknown":
            html = f"<span class='text-danger'>{record.type}</span>"
        elif record.type == "kdp":
            _html = "KDP"
            if obj_payment := record.kdppayment_set.first():
                _html += f"|{obj_payment.id}"
                base_url = reverse('kdp:list_kdp_payment')
                query_string = urlencode({'id': obj_payment.id})
                link_kdp_payment = f"{base_url}?{query_string}"
                # style = 'style = "color:green"'
                html = f"<a class='text-success' href='{link_kdp_payment}' target='_blank'>{_html}</a>"
            else:
                html = f"<span class='text-success'>{_html}</span>"
        return format_html(html)

    def render_service(self, value, record):
        html = ''
        if record.service.provider == "pingpong":
            html = f'[<span style = "color: rgba(0, 122, 255, 1)">{record.service.provider}</span>] {record.service.email}'
        elif record.service.provider == "payoneer":
            html = f'[<span style = "color: rgba(255,105,0,1)">{record.service.provider}</span>] {record.service.email}'
        elif record.service.provider == "lian_lian":
            html = f'[<span style = "color: rgba(82, 213, 85, 0.8)">{record.service.provider}</span>] {record.service.email}'
        else:
            html = f'[<span variant="info">{record.service.provider}</span>] {record.service.email}'
        return mark_safe(html)

    def render_bank(self, value, record):
        if record.bank.total_kdp_account:
            html = value
        else:
            html = f"<span class='text-danger'>{value}</span>"
        base_url = reverse('finance:list_bank')
        query_string = urlencode({'bank_number': record.bank.bank_number})
        link_bank = f"{base_url}?{query_string}"

        _html = f"<a href='{link_bank}' target='_blank'>{html}</a>"
        return mark_safe(_html)

    def render_kdp_account(self, value, record):
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value

    # def render_status(self, value, record):
    #     if record.status == "active":
    #         return mark_safe('<span class="text-success"><i class="fa fa-circle"></a></span>')
    #     elif record.status == "suspend":
    #         return mark_safe('<span class="text-danger"><i class="fa fa-circle"></a></span>')
    #     else:
    #         return mark_safe('<span class="text-secondary"><i class="fa fa-circle"></a></span>')


class ReceiveBankTable(tables.Table):
    action_column = Column(empty_values=(), verbose_name='Action', attrs={"td": {"style": "width:100px;"}}, orderable=False)

    class Meta:
        model = ReceivingBank
        fields = ["id", "bank_number", "total_kdp_account", "kdp_accounts", "routing", "service", "bank_country", "iban", "bic", "action_column"]

    def render_kdp_accounts(self, value, record):
        html = ""
        for acc in record.kdp_accounts.all():
            txt_class = "class='text-danger'" if acc.status != "active" else ""
            html += f"<small {txt_class}>{acc.username}</small>, <br/>"
        return mark_safe(html)

    def render_service(self, value, record):
        html = ''
        if record.service.provider == "pingpong":
            html = f'[<span style = "color: rgba(0, 122, 255, 1)">{record.service.provider}</span>] {record.service.email}'
        elif record.service.provider == "payoneer":
            html = f'[<span style = "color: rgba(255,105,0,1)">{record.service.provider}</span>] {record.service.email}'
        elif record.service.provider == "lian_lian":
            html = f'[<span style = "color: rgba(82, 213, 85, 0.8)">{record.service.provider}</span>] {record.service.email}'
        else:
            html = f'[<span variant="info">{record.service.provider}</span>] {record.service.email}'
        return mark_safe(html)

    def render_action_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        html += "</div>"
        return format_html(html)

class TransactionUploadTable(tables.Table):
    class Meta:
        model = TransactionUpload
        fields = ["id", "upload_name", "upload_size", "service", "created_at", "status", "note"]

    def render_upload_size(self, value, record):
        return human_readable_size(value)

    def render_status(self, value, record):
        if record.status == "pending":
            html = '<span class="badge badge-secondary font-weight-100">Pending</span>'
        elif record.status == "analyzed":
            html = '<span class="badge badge-success font-weight-100">Analyzed</span>'
        elif record.status == "error":
            html = '<span class="badge badge-danger font-weight-100">Error</span>'
        else:
            html = ""

        return mark_safe(html)
