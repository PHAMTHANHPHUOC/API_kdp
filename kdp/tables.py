from urllib.parse import urlencode, quote

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from django.db.models import Sum, FloatField, Count, Q
from django.db.models.functions import Coalesce
from django.urls import reverse
from django.utils import timezone
from django.utils.html import mark_safe, format_html
from django_tables2 import tables, Column

from .models import (
    KDPAccount, KDPDownloadSale, KDPSale, KDPPayment, KDPAccountHistory, KDPProduct,
    KDPDownloadSaleLog, KDPEmail, KDPTeam, KDPPaymentHistory, KDPCustomerCare, KDPProductTag, 
    KDPEmailForward, KDPDownloadProductPublish, KDPProductPublish, KDPProductPublishHistory, 
    KDPBookType, KDPNiche
)


User = get_user_model()


class KDPAccountTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)
    proxy = Column(empty_values=(), verbose_name='Proxy', orderable=False)
    date_interact = Column(empty_values=(), verbose_name='Date Use/Die', orderable=False)
    count = Column(empty_values=(), verbose_name='Count', orderable=False)

    class Meta:
        model = KDPAccount
        fields = (
            "id", "username", "date_interact", "amazon_id", "team", "total_order", "proxy", "bank_number",
            "tags", "criteria_tags", "note", "assigned_users", "count", "finance_status", "status", "edit_column"
        )

    def render_username(self, record, value):
        html = ''
        style = ''
        txt_class = "class='text-danger'" if record.status != "active" else ""
        customer_care_base_url = reverse("kdp:list_manage_account")
        customer_care_query_string = urlencode({"account": value})
        url_customer_care = f"{customer_care_base_url}?{customer_care_query_string}"

        country = record.country if record.country else "-"
        state = record.state if record.state else "-"
        html += (
            f"<span {txt_class}>{value}</span><br>"
            f"<small>TNM Browser ID: {record.browser.firebase_id}</small><br>"
            f"<span>Country: {country} | State: {state} </span><br> "
        )

        now = timezone.now()
        age = relativedelta(now, record.created_at)
        
        total_months = age.years * 12 + age.months
        
        if total_months > 0:
            age_text = f"{total_months} months"
        else:
            age_text = "Less than a month"

        html += f"<span>Age: {age_text} </span><br>"

        if record.mailservice_set.count() > 0:
            mail = record.mailservice_set.last().username
            mail_base_url = "https://inbox.thenewmoonteam.com/mail-list"
            mail_query_string = urlencode({"account_list": mail})
            mail_url = f"{mail_base_url}?{mail_query_string}"
            html += f"<a href='{mail_url}' target='_blank'>{mail}</a> </br>"

        if self.request.user.is_superuser or self.request.user.role == "leader":
            if record.is_care:
                style = 'style = "color:green"'
            html += f" | <small>" \
                    f"<a href='{url_customer_care}' target='_blank'><i class='fa fa-heartbeat' {style} ></i></a></small> "
        return mark_safe(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditAccountModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-envelope-plus btn-icon-only" \
                                    @click="openIsCareModal(\'{record.id}\')" > \
                                        <i class="fa fa-heartbeat" ></i> \
                                    </a>'
        if self.request.user.is_superuser:
            html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                    @click="deleteAccountKdp(\'{record.id}\', \'{record.username}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)

    def render_status(self, value, record):
        html = ''
        if record.status == "terminated":
            html = '<span class="text-danger"><i class="fa fa-circle"></i></span>'
        elif record.status == "active":
            html = '<span class="text-success"><i class="fa fa-circle"></i></span>'
        elif record.status == "locked":
            html = '<span class="text-dark"><i class="fa fa-circle"></i></span>'
        elif record.status == "suspended":
            html = '<span class="text-warning"><i class="fa fa-circle"></i></span>'
        else:
            html = '<span class="text-secondary"><i class="fa fa-circle"></i></span>'
        return mark_safe(html)

    def render_finance_status(self, value, record):
        html = ''
        if record.finance_status == "pending":
            html = '<span class="text-warning"><i class="fa fa-square"></i></span>'
        elif record.finance_status == "failed":
            html = '<span class="text-danger"><i class="fa fa-square"></i></span>'
        return mark_safe(html)

    def render_assigned_users(self, value, record):
        html = ""
        for user in record.assigned_users.all():
            if user == record.user:
                html += f"<small class='text-primary'><strong>{user.username}</strong></small>, <br/>"
            else:
                html += f"<small>{user.username}</small>, <br/>"
        return mark_safe(html)

    def render_proxy(self, value, record):
        return f"{record.browser.proxy_type}|{record.browser.proxy_ip}"

    def render_amazon_id(self, value, record):
        html = f"<span>{record.amazon_id}</span><br/>" \
               f"<span>{record.full_name}</span>"
        return mark_safe(html)

    def render_date_interact(self, value, record):
        html = ""
        if record.daily_date:
            html += f"<span class='small'>Last used date:</span><br><span class='small'>{record.daily_date.strftime('%m/%d/%Y')}</span><br>"
        if record.date_die:
            style = ""
            if not record.status == "active":
                style += f"style='color:red'"
            html += f"<span class='small'>Last date of death:</span><br><span class='small' {style}>{record.date_die.strftime('%m/%d/%Y')}</span>"
        return mark_safe(html)

    def render_total_order(self, value, record):
        html = f"{record.total_order}<br>"
        if record.last_date_order:
            html += f"<span class='small'>Last date order:</span><br><span class='small'>{record.last_date_order.strftime('%m/%d/%Y')}</span>"
        return mark_safe(html)

    def render_count(self, value, record):
        html = f'<span class="small"><b class="text-success">Products:</b><b> {record.kdpproductpublish_count}</b></span><br>'
        return mark_safe(html)


class KDPManageAccountTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)
    proxy = Column(empty_values=(), verbose_name='Proxy', orderable=False)
    # download_sale_version = Column(verbose_name="Sale version", orderable=False)
    payment = Column(empty_values=(), verbose_name='Payment', orderable=False)
    date_interact = Column(empty_values=(), verbose_name='Date Use/Die', orderable=False)
    count = Column(empty_values=(), verbose_name='Count', orderable=False)

    # auto = Column(empty_values=(), verbose_name='Auto')

    class Meta:
        model = KDPAccount
        fields = (
            "id", "username", "date_interact", "amazon_id", "team", "auto_version", "total_order",
            "payment", "proxy", "bank_number", "bank_ending", "tags", "note", "assigned_users", "count",
            "status", "edit_column"
        )

    def render_username(self, value, record):
        html = ""
        base_url = reverse('kdp:list_account_history')
        query_string = urlencode({'account_kdp': f"{record.id}-"})
        url_history_account = f"{base_url}?{query_string}"
        firebase_id = ''
        if record.browser:
            if record.browser.firebase_id:
                firebase_id = record.browser.firebase_id
        base_url2 = reverse('browser:list_finger')
        query_string2 = urlencode({'firebase_id': firebase_id})
        url_danabrowser = f"{base_url2}?{query_string2}"

        style = ''
        base_url_care = reverse('kdp:list_kdp_customer_care')
        query_string_care = urlencode({'account': value})
        url_customer_care = f"{base_url_care}?{query_string_care}"
        if record.is_care:
            style = 'style = "color:green"'

        if self.request.user.is_superuser:
            html_history_account = f"| <a href='{url_history_account}' target='_blank'><i class='fa fa-receipt'></i></a>"
        else:
            html_history_account = ""
        txt_class = "class='text-danger'" if record.status != "active" else ""

        country = record.country if record.country else '-'
        state = record.state if record.state else '-'
        html += (
            f"<span {txt_class}>{value}</span><br/>"
            f"<small>TNM Browser ID: {firebase_id}</small><br>"
            f"<span>Country: {country} | State: {state} </span><br> "
        )

        now = timezone.now()
        age = relativedelta(now, record.created_at)

        total_months = age.years * 12 + age.months

        if total_months > 0:
            age_text = f"{total_months} months"
        else:
            age_text = "Less than a month"

        html += f"<span>Age: {age_text} </span><br>"

        if record.mailservice_set.count() > 0:
            mail = record.mailservice_set.last().username
            mail_base_url = "https://inbox.thenewmoonteam.com/mail-list"
            mail_query_string = urlencode({"account_list": mail})
            mail_url = f"{mail_base_url}?{mail_query_string}"
            html += f"<a href='{mail_url}' target='_blank'>{mail}</a> </br>"

        html += (
            f"<a href='{url_danabrowser}' target='_blank'><i class='fa fa-globe'></i></a> "
            f"{html_history_account} | "
            f"<a href='{url_customer_care}' target='_blank'><i class='fa fa-heartbeat' {style} ></i></a></span> "
        )

        return format_html(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditAccountModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'

        if self.request.user.is_superuser:
            html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                    @click="deleteAccountKdp(\'{record.id}\', \'{record.username}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)

    def render_status(self, value, record):
        html = ''
        if record.status == "terminated":
            html = '<span class="text-danger"><i class="fa fa-circle"></i></span>'
        elif record.status == "active":
            html = '<span class="text-success"><i class="fa fa-circle"></i></span>'
        elif record.status == "locked":
            html = '<span class="text-dark"><i class="fa fa-circle"></i></span>'
        elif record.status == "suspended":
            html = '<span class="text-warning"><i class="fa fa-circle"></i></span>'
        else:
            html = '<span class="text-secondary"><i class="fa fa-circle"></i></span>'
        return mark_safe(html)

    def render_assigned_users(self, value, record):
        html = ""
        for user in record.assigned_users.all():
            if user == record.user:
                html += f"<small class='text-primary'><strong>{user.username}</strong></small>, <br/>"
            else:
                html += f"<small>{user.username}</small>, <br/>"
        return mark_safe(html)

    def render_proxy(self, value, record):
        proxy_type = ''
        proxy_ip = ''
        if record.browser:
            if record.browser.proxy_type:
                proxy_type = record.browser.proxy_type
            if record.browser.proxy_ip:
                proxy_ip = record.browser.proxy_ip
        email_forward = ''
        if record.email_forward:
            email_forward = record.email_forward
        return mark_safe(f"<span>{proxy_type}|{proxy_ip}<br><p style='font-size:11px'>{email_forward}</p></span>")

    def render_payment(self, value, record):
        html = f'<span class="small"><b class="text-success">Paid:</b><b> {record.units_payment_paid}|{record.total_payment_paid}</b></span><br>' \
               f'<span class="small"><b class="text-warning">Pending:</b><b> {record.units_payment_pending}|{record.total_payment_pending}</b></span><br>' \
               f'<span class="small"><b class="text-danger">Fail:</b><b> {record.units_payment_failed}|{record.total_payment_failed}</b></span><br>'
        return mark_safe(html)

    def render_count(self, value, record):
        html = f'<span class="small"><b class="text-success">Products:</b><b> {record.kdpproductpublish_count}</b></span><br>'
        return mark_safe(html)

    def render_bank_ending(self, value, record):
        if record.bank_ending:
            html = f'<span>*****{record.bank_ending}</span><br>' \
                   f'<span class="small">{record.bank_country}</span><br>'
            return mark_safe(html)
        else:
            return ""

    def render_amazon_id(self, value, record):
        html = f"<span>{record.amazon_id}</span><br/>" \
               f"<span>{record.full_name}</span>"
        return mark_safe(html)

    def render_date_interact(self, value, record):
        html = ""
        if record.daily_date:
            html += f"<span class='small'>Last used date:</span><br><span class='small'>{record.daily_date.strftime('%m/%d/%Y')}</span><br>"
        if record.date_die:
            style = ""
            if not record.status == "active":
                style += f"style='color:red'"
            html += f"<span class='small'>Last date of death:</span><br><span class='small' {style}>{record.date_die.strftime('%m/%d/%Y')}</span>"
        return mark_safe(html)


class KDPDownloadSaleTable(tables.Table):
    class Meta:
        model = KDPDownloadSale
        fields = ("kdp_account", "kdp_account__team", "sale_json_name", "payment_json_name", "created_at", "status")

    def render_status(self, value, record):
        if record.status == "pending":
            return mark_safe('<span class="badge badge-secondary font-weight-100">Pending</span>')
        elif record.status == "analyzed":
            return mark_safe('<span class="badge badge-success font-weight-100">Analyzed</span>')
        else:
            return value

    def render_kdp_account(self, value, record):
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value


class KDPDownloadSaleLogTable(tables.Table):
    class Meta:
        model = KDPDownloadSaleLog
        fields = ("id", "created_at", "kdp_account", "kdp_account__team", "log", "type")

    def render_log(self, value, record):
        html = ''
        html += f'<span style=" max-width: 100%;display: -webkit-box; -webkit-line-clamp: 5; ' \
                f'-webkit-box-orient: vertical; overflow: hidden; text-overflow: ellipsis;">{str(record.log).replace("<", " ")}</span>'
        return format_html(html)

    def render_kdp_account(self, value, record):
        html = ""
        base_url2 = reverse('browser:list_finger')
        query_string2 = urlencode({'firebase_id': record.kdp_account.browser.firebase_id})
        url_danabrowser = f"{base_url2}?{query_string2}"

        if record.kdp_account.team:
            code = f"{record.kdp_account.team.code}"
        else:
            code = " "

        base_url3 = reverse('kdp:list_manage_account')
        query_string3 = urlencode({'username': value})
        url_manage_account = f"{base_url3}?{query_string3}"

        txt_class = "class='text-danger'" if record.kdp_account.status != "active" else ""
        html += f"<a href='{url_manage_account}' target='_blank' {txt_class}>{value}</a><br/>" \
                f"<small><a href='{url_danabrowser}' target='_blank'>{record.kdp_account.browser.firebase_id}</a> | " \
                f"{code}</small>"
        return format_html(html)


class KDPSaleTable(tables.Table):
    image = tables.columns.Column(empty_values=(), orderable=False)
    title = tables.columns.Column(empty_values=())
    asin = tables.columns.Column(empty_values=())
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)

    class Meta:
        model = KDPSale
        fields = ("ordered_at", "image", "title", "asin", "marketplace", "units_sold",
                  "listing_price", "royalty", "currency", "kdp_account", "kdp_account__team",
                  "kdp_product_publish__related_users", "edit_column")

    def render_image(self, value, record):
        html = ""
        if record.kdp_product_publish and record.kdp_product_publish.image_url:
            html += f"<img src='{record.kdp_product_publish.image_url}' width='55'/>"
        elif record.kdp_product_publish:
            html += f"<img src='https://images-na.ssl-images-amazon.com/images/P/{record.kdp_product_publish.asin}.01._SCTZZZZZZZ_.jpg' width='55'/>"
        return mark_safe(html)

    def render_title(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.publish_date:
            publish_date = f" - {record.kdp_product_publish.publish_date.strftime('%B %d, %Y')}"
        else:
            publish_date = ''
        if record.kdp_product_publish and record.kdp_product_publish.status and record.kdp_product_publish.status == 'die':
            style = f'style="color : #FF5C5C"'
        else:
            style = ''
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            href = f"https://amazon.com/dp/{record.kdp_product_publish.asin}"
        else:
            href = ""
        if record.kdp_product_publish and record.kdp_product_publish.title:
            title = record.kdp_product_publish.title
        else:
            title = ""
        html = f'<span><a href={href} target="_blank" {style}>{title}</a>' \
               f'<small style="color: #565959">{publish_date}</small></span>'
        return mark_safe(html)

    def render_asin(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            asin = record.kdp_product_publish.asin
        else:
            asin = ''
        if record.kdp_product_publish and record.kdp_product_publish.isbn:
            isbn = record.kdp_product_publish.isbn
        else:
            isbn = ""
        html = f"{asin}<br><small>{isbn}</small>"
        return mark_safe(html)

    def render_royalty(self, value):
        return round(value, 2)

    def render_kdp_account(self, value, record):
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value

    def render_kdp_product_publish__related_users(self, value, record):
        html = ""
        if record.kdp_product_publish:
            for user in record.kdp_product_publish.related_users.all():
                username = str(user.username).split('@')[0]
                if user.role == 'designer':
                    style = 'style="color:#FF00FF"'
                elif user.role == 'rnd':
                    style = 'style="color:#33CC33"'
                elif user.role == 'publisher':
                    style = 'style="color:#0000FF"'
                elif user.role == 'indexer':
                    style = 'style="color:#808000"'
                else:
                    style = ''
                html += f"<small {style}>{username}</small>, "
        return mark_safe(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="AddRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:green" class="fa fa-fw fa-plus"></i> \
                               </a>' \
                f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="MinusRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:red" class="fa fa-fw fa-minus"></i> \
                               </a>'
        html += "</div>"
        return format_html(html)


class KDPSaleRnDTable(tables.Table):
    image = tables.columns.Column(empty_values=())
    title = tables.columns.Column(empty_values=())
    asin = tables.columns.Column(empty_values=())
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)

    class Meta:
        model = KDPSale
        fields = ("ordered_at", "image", "title", "asin", "marketplace", "units_sold", "kdp_account",
                  "kdp_account__team", "kdp_product_publish__related_users", "edit_column")

    def render_image(self, value, record):
        html = ""
        if record.kdp_product_publish and record.kdp_product_publish.image_url:
            html += f"<img src='{record.kdp_product_publish.image_url}' width='55'/>"
        elif record.kdp_product_publish:
            html += f"<img src='https://images-na.ssl-images-amazon.com/images/P/{record.kdp_product_publish.asin}.01._SCTZZZZZZZ_.jpg' width='55'/>"
        return mark_safe(html)

    def render_title(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.publish_date:
            publish_date = f" - {record.kdp_product_publish.publish_date.strftime('%B %d, %Y')}"
        else:
            publish_date = ''
        if record.kdp_product_publish and record.kdp_product_publish.status and record.kdp_product_publish.status == 'die':
            style = f'style="color : #FF5C5C"'
        else:
            style = ''
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            href = f"https://amazon.com/dp/{record.kdp_product_publish.asin}"
        else:
            href = ""
        if record.kdp_product_publish and record.kdp_product_publish.title:
            title = record.kdp_product_publish.title
        else:
            title = ""
        html = f'<span><a href={href} target="_blank" {style}>{title}</a>' \
               f'<small style="color: #565959">{publish_date}</small></span>'
        return mark_safe(html)

    def render_asin(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            asin = record.kdp_product_publish.asin
        else:
            asin = ''
        if record.kdp_product_publish and record.kdp_product_publish.isbn:
            isbn = record.kdp_product_publish.isbn
        else:
            isbn = ""
        html = f"{asin}<br><small>{isbn}</small>"
        return mark_safe(html)

    def render_kdp_product_publish__related_users(self, value, record):
        html = ""
        if record.kdp_product_publish:
            for user in record.kdp_product_publish.related_users.all():
                username = str(user.username).split('@')[0]
                if user.role == 'designer':
                    style = 'style="color:#FF00FF"'
                elif user.role == 'rnd':
                    style = 'style="color:#33CC33"'
                elif user.role == 'publisher':
                    style = 'style="color:#0000FF"'
                elif user.role == 'indexer':
                    style = 'style="color:#808000"'
                else:
                    style = ''
                html += f"<small {style}>{username}</small>, "
        return mark_safe(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="AddRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:green" class="fa fa-fw fa-plus"></i> \
                               </a>' \
                f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="MinusRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:red" class="fa fa-fw fa-minus"></i> \
                               </a>'
        html += "</div>"
        return format_html(html)


class KDPPaymentTable(tables.Table):
    sale_period = tables.columns.Column(empty_values=())
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)
    bank_number = Column(empty_values=(), verbose_name="Bank number")

    class Meta:
        model = KDPPayment
        fields = (
            "id", "kdp_account", "kdp_account__team", "payment_number", "marketplace", "sale_period", "payment_date",
            "accrued_royalty",
            "payout_amount", "bank_number", "finance_transaction", "status", "edit_column")

    def render_kdp_account(self, value, record):
        txt_class = "class='text-danger'" if record.kdp_account.status != "active" else ""
        html = f'<span {txt_class}>{value}</span>'
        style = ''
        base_url = reverse('kdp:list_kdp_customer_care')
        query_string = urlencode({'account': value})
        url_customer_care = f"{base_url}?{query_string}"

        if self.request.user.is_superuser or self.request.user.role == "leader":
            if record.is_care:
                style = 'style = "color:green"'
            html += f"|<small>" \
                    f"<a href='{url_customer_care}' target='_blank'><i class='fa fa-heartbeat' {style} ></i></a></small> " \
                    f"<br/><small>{record.kdp_account.full_name}</small>"
        return mark_safe(html)

    def render_sale_period(self, value, record):
        return f"{record.sale_period_start.strftime('%m/%d/%Y')} - {record.sale_period_end.strftime('%m/%d/%Y')}"

    def render_status(self, value, record):
        html = ''
        if value == "Pending":
            html = '<span class="badge badge-warning font-weight-100">Pending</span>'
        elif value == "Paid":
            html = '<span class="badge badge-success font-weight-100">Paid</span>'
        elif value == "Failed":
            html = '<span class="badge badge-danger font-weight-100">Failed</span>'
        elif value == 'Resolved':
            html = '<span class="badge badge-dark font-weight-100">Resolved</span>'
        elif value == 'Freeze':
            html = '<span class="badge badge-info font-weight-100">Freeze</span>'
        elif value == 'Appeal':
            html = '<span class="badge badge-primary font-weight-100">Appeal</span>'
        return mark_safe(html)

    def render_accrued_royalty(self, value, record):
        return f"{value} {record.currency}"

    def render_payout_amount(self, value, record):
        if record.status == 'Pending' or record.status == 'Freeze':
            return f"{value} {record.currency}"
        else:
            return f"{value} {record.currency_rate}"

    def render_bank_number(self, value, record):
        html = ""
        if record.kdp_account and record.kdp_account.finance_bank:
            html += f"{record.kdp_account.bank_number}"
            obj_bank = record.kdp_account.finance_bank
            if obj_bank:
                html += f"<br/><small>{obj_bank.service.provider}|{obj_bank.service.email}</small>"
        return format_html(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditPaymentModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-envelope-plus btn-icon-only" \
                                            @click="openIsCareModal(\'{record.id}\')" > \
                                                <i class="fa fa-heartbeat" ></i> \
                                            </a></div>'
        return format_html(html)

    def render_finance_transaction(self, value, record):
        base_url = reverse('finance:list_transaction')
        query_string = urlencode({'code': record.finance_transaction.code})
        link_transaction = f"{base_url}?{query_string}"
        # style = 'style = "color:green"'
        html = f"<a href='{link_transaction}' target='_blank'>{record.finance_transaction.code}</a>"
        return mark_safe(html)


class KDPAccountHistoryTable(tables.Table):
    class Meta:
        model = KDPAccountHistory
        fields = ("created_at", "action", "edited_by", "type", "account_kdp", "value_old", "value_new")

    def render_action(self, value, record):
        if record.action == "delete":
            return mark_safe('<span class="p-2 small alert alert-danger" >Delete</span>')
        else:
            return mark_safe(f"<span class='p-2 small alert alert-info' >{value}</span>")

    def render_type(self, value, record):
        if record.type == "change_username":
            return mark_safe(f"<span style='color: #FF8C00' >{value}</span>")
        elif record.type == "change_password":
            return mark_safe(f"<span style='color: #FFD700' >{value}</span>")
        elif record.type == "change_2fa":
            return mark_safe(f"<span style='color: #7CFC00' >{value}</span>")
        elif record.type == "change_banknumber":
            return mark_safe(f"<span style='color: #00CED1' >{value}</span>")
        elif record.type == "change_proxy":
            return mark_safe(f"<span style='color: #0000CD' >{value}</span>")
        elif record.type == "change_phone":
            return mark_safe(f"<span style='color: #8A2BE2' >{value}</span>")
        elif record.type == "change_status":
            return mark_safe(f"<span style='color: #2BC4E2' >{value}</span>")
        elif record.type == "change_assign_user":
            return mark_safe(f"<span style='color: #CC0000' >{value}</span>")
        elif record.type == "change_bod":
            return mark_safe(f"<span style='color: #FF00FF' >{value}</span>")
        else:
            return mark_safe(f"<span>{value}</span>")


class KDPAccountHistoryPublicTable(tables.Table):
    class Meta:
        model = KDPAccountHistory
        fields = ("created_at", "action", "type", "account_kdp", "value_old", "value_new")

    def render_action(self, value, record):
        if record.action == "delete":
            return mark_safe('<span class="p-2 small alert alert-danger" >Delete</span>')
        else:
            return mark_safe(f"<span class='p-2 small alert alert-info' >{value}</span>")

    def render_type(self, value, record):
        if record.type == "change_username":
            return mark_safe(f"<span style='color: #FF8C00' >{value}</span>")
        elif record.type == "change_password":
            return mark_safe(f"<span style='color: #FFD700' >{value}</span>")
        elif record.type == "change_2fa":
            return mark_safe(f"<span style='color: #7CFC00' >{value}</span>")
        elif record.type == "change_banknumber":
            return mark_safe(f"<span style='color: #00CED1' >{value}</span>")
        elif record.type == "change_proxy":
            return mark_safe(f"<span style='color: #0000CD' >{value}</span>")
        elif record.type == "change_phone":
            return mark_safe(f"<span style='color: #8A2BE2' >{value}</span>")
        elif record.type == "change_status":
            return mark_safe(f"<span style='color: #2BC4E2' >{value}</span>")
        elif record.type == "change_assign_user":
            return mark_safe(f"<span style='color: #CC0000' >{value}</span>")
        elif record.type == "change_bod":
            return mark_safe(f"<span style='color: #FF00FF' >{value}</span>")
        else:
            return mark_safe(f"<span>{value}</span>")


class KDPProductTable(tables.Table):
    image = tables.columns.Column(empty_values=())
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)
    sale = Column(empty_values=(),
                  verbose_name=format_html('Total Sale <small><i class="fas fa-question-circle"></i></small>'),
                  order_by=('total_units_sold',), attrs={
            'th': {'title': 'US: Unit Solds , Rty: Royalty', 'data-placement': 'top', 'data-toggle': 'tooltip'},
            'td': {"style": "width:110px;"}})
    product_detail = Column(empty_values=(), verbose_name='Product Detail', orderable=False, attrs={'td': {"style": "width:170px;"}})
    categories = Column(empty_values=(), verbose_name='Categories', orderable=False, attrs={'td': {"style": "width:120px;"}})

    class Meta:
        model = KDPProduct
        fields = (
            "publish_date", "image", "title", "sale", "product_detail",
            "kdp_account",
            "book_type", "categories", "tags", "related_users", "edit_column")

    def render_image(self, value, record):
        html = f"<img src='{record.image_url}' width='55'/>"
        return mark_safe(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        if self.request.user.role == "leader" or self.request.user.is_superuser or self.request.user.role == "rnd":
            html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditProductModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        else:
            html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                                           @click="AddRelatedUsers(\'{record.id}\')" > \
                                               <i style="color:green" class="fa fa-fw fa-plus"></i> \
                                           </a>' \
                    f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                                           @click="MinusRelatedUsers(\'{record.id}\')" > \
                                               <i style="color:red" class="fa fa-fw fa-minus"></i> \
                                           </a>'

            html += "</div>"
        #     html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
        #             @click="deleteProductKdp(\'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)

    def render_kdp_account(self, value, record):
        if record.kdp_account.team:
            html_team = f"<small><b>Team:</b> {record.kdp_account.team}</small>"
        else:
            html_team = f"<small></small>"
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span><br>{html_team}')
        else:
            return mark_safe(f'<span>{value}</span><br>{html_team}')

    def render_title(self, value, record):
        if record.status == 'die':
            html = f'<a style="color:#FF5C5C" href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        else:
            html = f'<a href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        return mark_safe(html)

    def render_tags(self, value, record):
        html = ""
        for tag in record.tags.all():
            html += f"<small>{tag.name}</small>, <br/>"
        return mark_safe(html)

    def render_related_users(self, value, record):
        html = ""
        for user in record.related_users.all():
            username = str(user.username).split('@')[0]
            if user.role == 'designer':
                style = 'style="color:#FF00FF"'
            elif user.role == 'rnd':
                style = 'style="color:#33CC33"'
            elif user.role == 'publisher':
                style = 'style="color:#0000FF"'
            elif user.role == 'indexer':
                style = 'style="color:#808000"'
            else:
                style = ''
            html += f"<small {style}>{username}</small>, "
        return mark_safe(html)

    def render_asin(self, value, record):
        html = f"{value}<br><small>{record.isbn}</small>"
        return mark_safe(html)

    def render_sale(self, value, record):
        html = f"<small><b>US:</b> {record.total_units_sold}</small><br>"
        if self.request.user.role == "leader" or self.request.user.is_superuser:
            html += f"<small><b>Rty:</b> {record.total_royalty}</small>"
        return mark_safe(html)

    def render_product_detail(self, value, record):
        html = ""
        if self.request.user.is_superuser or self.request.user.role == "leader":
            html += f"<small><b>Author:</b> {record.author}</small><br>" \
                
        html += f"<small><b>Asin:</b> {record.asin}</small><br>" \
                f"<small><b>ISBN:</b>  {record.isbn}</small>"
        return mark_safe(html)

    def render_categories(self, value, record):
        html = f"<small><b>Niche:</b> {record.niche}</small><br>" \
               f"<small><b>Ages:</b> {record.get_ages_display()}</small><br>" \
               f"<small><b>TM-Level:</b> {record.get_trademark_level_display()}</small><br>" \
               f"<small><b>Idea:</b> {record.idea}</small>"
        return mark_safe(html)


class KDPProductRnDTable(tables.Table):
    image = tables.columns.Column(empty_values=(), orderable=False)
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)

    class Meta:
        model = KDPProduct
        fields = (
            "publish_date", "image", "title", "total_units_sold", "author", "asin", "kdp_account", "kdp_account__team",
            "type", "tags", "related_users", "edit_column")

    def render_image(self, value, record):
        html = f"<img src='{record.image_url}' width='55'/>"
        return mark_safe(html)

    def render_title(self, value, record):
        if record.status == 'die':
            html = f'<a style="color:#FF5C5C" href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        else:
            html = f'<a href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        return mark_safe(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="AddRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:green" class="fa fa-fw fa-plus"></i> \
                               </a>' \
                f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                               @click="MinusRelatedUsers(\'{record.id}\')" > \
                                   <i style="color:red" class="fa fa-fw fa-minus"></i> \
                               </a>'

        html += "</div>"
        return format_html(html)

    def render_tags(self, value, record):
        html = ""
        for tag in record.tags.all():
            html += f"<small>{tag.name}</small>, <br/>"
        return mark_safe(html)

    def render_related_users(self, value, record):
        html = ""
        for user in record.related_users.all():
            username = str(user.username).split('@')[0]
            if user.role == 'designer':
                style = 'style="color:#FF00FF"'
            elif user.role == 'rnd':
                style = 'style="color:#33CC33"'
            elif user.role == 'publisher':
                style = 'style="color:#0000FF"'
            elif user.role == 'indexer':
                style = 'style="color:#808000"'
            else:
                style = ''
            html += f"<small {style}>{username}</small>, "
        return mark_safe(html)

    def render_asin(self, value, record):
        html = f"{value}<br><small>{record.isbn}</small>"
        return mark_safe(html)


class KDPEmailTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit')
    team_edit = Column(empty_values=(), verbose_name='Team')

    class Meta:
        model = KDPEmail
        fields = ("id", "date", "team_edit", "kdp_account", "name", "title", "status", "edit_column")

    def render_title(self, value, record):
        html = ''
        if record.short_content:
            if not record.short_content.find('<html') == -1 \
                    or not record.short_content.find('<img') == -1 \
                    or not record.short_content.find('<style') == -1:
                short_content = f''
            else:
                short_content = f'<small style="color:#5f6368; ">- {str(record.short_content)}</small>'
        else:
            short_content = ''
        html += f'<span style=" max-width: 100%;display: -webkit-box; -webkit-line-clamp: 1; ' \
                f'-webkit-box-orient: vertical; overflow: hidden; text-overflow: ellipsis; ">{value} {short_content}</span>'
        return format_html(html)

    def render_kdp_account(self, value, record):
        html = ""
        base_url2 = reverse('browser:list_finger')
        query_string2 = urlencode({'firebase_id': record.kdp_account.browser.firebase_id})
        url_danabrowser = f"{base_url2}?{query_string2}"
        txt_class = "class='text-danger'" if record.kdp_account.status != "active" else ""

        # html = f'{value}</br><small>{record.kdp_account.browser.firebase_id}</small>'
        html += f"<span {txt_class}>{value}</span><br/><small>{record.kdp_account.browser.firebase_id} | " \
                f"<a href='{url_danabrowser}' target='_blank'><i class='fa fa-globe'></i></a> "
        return format_html(html)

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        # if self.request.user.role == "leader" or self.request.user.is_superuser:
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                        @click="openEditEmailModal(\'{record.id}\')" > \
                            <i class="fa fa-fw fa-pencil-alt"></i> \
                        </a>'
        html += "</div>"
        return format_html(html)

    def render_name(self, record, value):
        html = f"{value}<br><small style='color:#5f6368'>{record.email_forward}</small"
        return format_html(html)

    def render_team_edit(self, record, value):
        html = ""
        if record.kdp_account:
            if record.kdp_account.team:
                html += f"<span>{record.kdp_account.team}</span>"
        else:
            if record.email_forward:
                if record.email_forward.team:
                    html += f"<span>{record.email_forward.team}</span>"
        return format_html(html)


class KDPTeamTable(tables.Table):
    action_column = Column(empty_values=(), verbose_name='Action', attrs={"td": {"style": "width:100px;"}},
                           orderable=False)
    member = Column(empty_values=(), verbose_name='Member')

    class Meta:
        model = KDPTeam
        fields = ('name', 'code', 'leader', 'member', 'action_column')

    def render_action_column(self, record):
        base_url = reverse('kdp:detail_kdp_team')
        query_string = urlencode({'team_id': record.id})
        url_detail_team = f"{base_url}?{query_string}"
        html = '<div class="btn-group mr-2" role="group">'
        html += f"<a class='btn btn-sm btn-pencil btn-icon-only' href='{url_detail_team}' target='_blank'><i class='fa fa-fw fa-pencil-alt'></i></a> </div>"
        return format_html(html)

    def render_member(self, record):
        count_member = 0
        for user in record.assigned_users.all():
            if not user.role == "leader":
                count_member += 1
        return count_member


class KDPTeamDetailTable(tables.Table):
    action_column = Column(empty_values=(), verbose_name='Action', attrs={"td": {"style": "width:100px;"}})

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", 'role', "action_column")

    def render_action_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                            @click="deleteMember(\'{record.id}\', \'{record.username}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)


class KDPPaymentHistoryTable(tables.Table):
    class Meta:
        model = KDPPaymentHistory
        fields = (
            "created_at", "action", "edited_by", "type", "account_kdp", "payment_number", "value_old", "value_new")

    def render_action(self, value, record):
        if record.action == "delete":
            return mark_safe('<span class="p-2 small alert alert-danger" >Delete</span>')
        else:
            return mark_safe(f"<span class='p-2 small alert alert-info' >{value}</span>")


class KDPCustomerCareTable(tables.Table):
    class Meta:
        model = KDPCustomerCare
        fields = ("created_at", "edited_by", "type", "kdp_account", "reason", "content")

    def render_kdp_account(self, value, record):
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value


class KDPProductTagTable(tables.Table):
    class Meta:
        model = KDPProductTag
        fields = ("id", "name", "slug", "description")


class KDPBookTypeTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)
    class Meta:
        model = KDPBookType
        fields = ("id", "type", "sub_type", "code", "edit_column")
    
    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditBookTypeModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                @click="deleteBookType(\'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)


class KDPNicheTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit', orderable=False)

    class Meta:
        model = KDPNiche
        fields = ("id", "niche", "sub_niche", "code", "edit_column")

    def render_edit_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditNicheModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
        html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                @click="deleteNiche(\'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)


class KDPAuthorTable(tables.Table):
    authors = Column(
        empty_values=(),
        verbose_name="Authors",
        orderable=False,
    )

    class Meta:
        model = KDPAccount
        fields = ("id", "username", "authors")

    def render_username(self, value, record):
        if record.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value

    def render_authors(self, record):
        html = ""
        # Get the current filter value for authors
        author_filter = self.request.GET.get('list_author', '').strip()
        filtered_authors = [author.strip().lower() for author in author_filter.split(',') if author.strip()]

        # Get all authors and their products
        author_products = (
            record.kdpproductpublish_set
            .exclude(author__isnull=True)
            .exclude(author='')
            .values('author')
            .distinct()
        )

        # Get all sales for this account 
        all_sales = KDPSale.objects.filter(kdp_account=record)

        for author_data in author_products:
            author = author_data['author']
            
            # Determine if this author should be highlighted
            is_highlighted = any(author.lower().find(f_author) >= 0 for f_author in filtered_authors)
            
            # Get all ASINs for this author
            asins = record.kdpproductpublish_set.filter(
                author=author
            ).values_list('asin', flat=True)

            # Create Q object for all ASINs
            asin_filter = Q()
            for asin in asins:
                if asin:
                    asin_filter |= Q(order_number__contains=asin)

            # Get sales stats in a single query
            if asin_filter:
                sales_stats = all_sales.filter(asin_filter).aggregate(
                    sales_count=Count('id'),
                    units_sum=Sum('units_sold'),
                    royalty_sum=Sum('royalty')
                )
                
                sales = sales_stats['sales_count'] or 0
                units = sales_stats['units_sum'] or 0
                royalty = sales_stats['royalty_sum'] or 0
            else:
                sales = units = royalty = 0

            if self.request.user.is_superuser or self.request.user.role == "leader":
                author_display = f'<mark style="background-color: #FFEB3B; padding: 2px 4px; border-radius: 2px; font-weight: bold">{author}</mark>' if is_highlighted else author
                html += (
                    f"<small>{author_display} - "
                    f'<strong>Sales: <span class="text-success">{sales}</span></strong>, '
                    f'<strong>U.S: <span class="text-info">{units}</span></strong>, '
                    f'<strong>Royalty: <span class="text-warning">${royalty:.2f}</span></strong>'
                    f"</small><br>"
                )
            else:
                author_display = f'<mark style="background-color: #FFEB3B; padding: 2px 4px; border-radius: 2px; font-weight: bold">{author}</mark>' if is_highlighted else author
                html += f"<small>{author_display}</small><br>"

        return mark_safe(html)


class KDPEmailForwardTable(tables.Table):
    action_column = Column(empty_values=(), verbose_name='Action', attrs={"td": {"style": "width:100px;"}},
                           orderable=False)

    class Meta:
        model = KDPEmailForward
        fields = ("id", "team", "username", "password", "note", "status", "action_column")

    def render_action_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        if self.request.user.is_superuser:
            html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                            @click="openEditModal(\'{record.id}\')" > \
                                <i class="fa fa-fw fa-pencil-alt"></i> \
                            </a>'
            html += f' <a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                    @click="deleteEmailForward(\'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        html += "</div>"
        return format_html(html)

    def render_status(self, record, value):
        if record.status == "failed":
            return mark_safe(f"<span style='color: red' >{value}</span>")
        return mark_safe(f"<span >{value}</span>")


class KDPEmailForwardPublisherTable(tables.Table):
    class Meta:
        model = KDPEmailForward
        fields = ("id", "team", "username", "note", "status")

    def render_status(self, record, value):
        if record.status == "failed":
            return mark_safe(f"<span style='color: red' >{value}</span>")
        return mark_safe(f"<span >{value}</span>")


class KDPDownloadProductPublishTable(tables.Table):
    class Meta:
        model = KDPDownloadProductPublish
        fields = ("kdp_account", "kdp_account__team", "publish_csv_name", "publish_csv", "created_at", "status")

    def render_status(self, value, record):
        if record.status == "pending":
            return mark_safe('<span class="badge badge-secondary font-weight-100">Pending</span>')
        elif record.status == "analyzed":
            return mark_safe('<span class="badge badge-success font-weight-100">Analyzed</span>')
        else:
            return value

    def render_kdp_account(self, value, record):
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span>')
        else:
            return value


class KDPProductPublishTable(tables.Table):
    image = tables.columns.Column(empty_values=())
    sale_info = Column(
        empty_values=(), 
        verbose_name=format_html('Sale Info <small><i class="fas fa-question-circle"></i></small>'),
        order_by=('total_units_sold',), 
        attrs={
            'th': {'title': 'Pr: Price, Rty: Royalty, US: Units Sold', 'data-placement': 'top', 'data-toggle': 'tooltip'},
            'td': {"style": "width:110px;"},
        }
    )
    marketplace = Column(empty_values=(), verbose_name='Marketplace', orderable=False)
    product_details = Column(empty_values=(), verbose_name='Product Details', orderable=False, attrs={'td': {"style": "width:170px;"}})
    book_metadata = Column(empty_values=(), verbose_name='Book Metadata', orderable=False, attrs={'td': {"style": "width:120px;"}})
    status = Column(empty_values=(), verbose_name='Status', attrs={"td": {"style": "width:160px;"}})
    related_users = Column(empty_values=(), accessor='related_users', verbose_name='Participants', orderable=False)
    action_column = Column(empty_values=(), verbose_name='Action', orderable=False)

    class Meta:
        model = KDPProductPublish
        fields = ("id", "publish_date", "image", "title", "sale_info", "marketplace", "product_details", "book_metadata", "status",
                  "kdp_account", "tags", "related_users", "action_column")

    def render_image(self, value, record):
        html = ""
        if record.image_url:
            html += f"<img src='{record.image_url}' width='55'/>"
        else:
            html += f"<img src='https://images-na.ssl-images-amazon.com/images/P/{record.asin}.01._SCTZZZZZZZ_.jpg' width='55'/>"
        return mark_safe(html)

    def render_title(self, value, record):
        if record.status == "Blocked":
            html = f'<a style="color:#FF5C5C" href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        else:
            html = f'<a href="https://amazon.com/dp/{record.asin}" target="_blank">{record.title}</a>'
        return mark_safe(html)

    def render_sale_info(self, value, record):
        html = f"<small><b>Pr:</b> {record.price}</small> <small>{record.currency}</small><br>"
        if self.request.user.role == "leader" or self.request.user.is_superuser:
            html += f"<small><b>Rty:</b> {record.total_royalty}</small><br>"
        html += f"<small><b>US:</b> {record.total_units_sold}</small><br>"
        return mark_safe(html)

    def render_marketplace(self, value, record):
        html = ""
        sales_data = KDPSale.objects.filter(kdp_product_publish=record).values('marketplace').annotate(
            total_units=Coalesce(Sum('units_sold'), 0),
            total_royalty=Coalesce(Sum('royalty'), 0.0, output_field=FloatField())
        )

        for sale in sales_data:
            marketplace = sale['marketplace']
            units = sale['total_units']
            royalty = sale['total_royalty']
            html += f"<small><b>{marketplace}:</b> US: {units} - Rty: ${royalty:.2f}</small><br>"

        return mark_safe(html)

    def render_product_details(self, value, record):
        html = ""
        if self.request.user.is_superuser or self.request.user.role == "leader":
            html += f"<small><b>Author:</b> <a href='?author={quote(str(record.author))}'>{record.author}</a></small><br>" \

        html += f"<small><b>Asin:</b><a href='?list_asin={quote(str(record.asin))}'>{record.asin}</a></small><br>" \
                f"<small><b>ISBN:</b>  {record.isbn}</small>"
        return mark_safe(html)

    def render_book_metadata(self, value, record):
        html = f"<small><b>Type:</b> {record.book_type}</small><br>" \
               f"<small><b>Niche:</b> {record.niche}</small><br>" \
               f"<small><b>Ages:</b> {record.get_ages_display()}</small><br>" \
               f"<small><b>TM Level:</b> {record.get_trademark_level_display()}</small><br>" \
               f"<small><b>Idea:</b> {record.idea}</small>"
        return mark_safe(html)

    def render_status(self, value, record):
        style = ""
        if value == "Draft":
            style += "color:#0F1111;"
        elif value == "In Review":
            style += "color:#C45500;"
        elif value == "Live":
            style += "color:#007600;"
        elif value == "Blocked":
            style += "color:#D00;"

        html = f'<div style="{style}"><b>{str(value)}</b></div>'
        if record.last_edit_date:
            html += f'<div style="font-size:75%">Modified on <b>{record.last_edit_date.strftime("%m-%d-%Y")}</b></div>'
        if record.release_date:
            html += f'<div style="font-size:75%">Submitted on <b>{record.release_date.strftime("%m-%d-%Y")}</b></div>'

        return format_html(html)

    def render_kdp_account(self, value, record):
        if record.kdp_account.team:
            html_team = f"<small><b>Team:</b> {record.kdp_account.team}</small>"
        else:
            html_team = f"<small></small>"
        if record.kdp_account.status != "active":
            return mark_safe(f'<span class="text-danger">{value}</span><br>{html_team}')
        else:
            return mark_safe(f"<span>{value}</span><br>{html_team}")

    def render_tags(self, value, record):
        html = ""
        for tag in record.tags.all():
            html += f"<small>{tag.name}</small>, <br/>"
        return format_html(html)

    def render_related_users(self, value, record):
        users = record.related_users.all()
        if not users:
            return mark_safe("—")

        html = ""
        for user in users:
            username = str(user.username).split('@')[0]
            if user.role == 'designer':
                style = 'style="color:#FF00FF"'
            elif user.role == 'rnd':
                style = 'style="color:#33CC33"'
            elif user.role == 'publisher':
                style = 'style="color:#0000FF"'
            elif user.role == 'indexer':
                style = 'style="color:#808000"'
            else:
                style = ''
            html += f"<small {style}>{username}</small>, "

        # Remove trailing comma and space
        html = html.rstrip(', ')
        return mark_safe(html)

    def render_action_column(self, record):
        html = '<div class="btn-group mr-2" role="group">'
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                        @click="openEditModal(\'{record.id}\')" > \
                            <i class="fa fa-fw fa-pencil-alt"></i> \
                        </a>'
        html += "</div>"
        return format_html(html)


class KDPProductPublishHistoryTable(tables.Table):
    class Meta:
        model = KDPProductPublishHistory
        fields = ("created_at", "kdp_product_publish", "kdp_product_publish__kdp_account__team",
                  "kdp_product_publish__kdp_account", "type", "value_old", "value_new")

    def render_kdp_product_publish(self, value, record):
        html = f"<span>{record.kdp_product_publish.id} - {value}</span>"
        return format_html(html)


class KDPPersonalReportTable(tables.Table):
    image = tables.columns.Column(empty_values=())
    title = tables.columns.Column(empty_values=())
    asin = tables.columns.Column(empty_values=())

    class Meta:
        model = KDPSale
        fields = ("ordered_at", "image", "title", "asin", "marketplace", "units_sold",
                  "kdp_account__team", "kdp_product_publish__related_users")

    def render_image(self, value, record):
        html = ""
        if record.kdp_product_publish and record.kdp_product_publish.image_url:
            html += f"<img src='{record.kdp_product_publish.image_url}' width='55'/>"
        elif record.kdp_product_publish:
            html += f"<img src='https://images-na.ssl-images-amazon.com/images/P/{record.kdp_product_publish.asin}.01._SCTZZZZZZZ_.jpg' width='55'/>"
        return mark_safe(html)

    def render_title(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.publish_date:
            publish_date = f" - {record.kdp_product_publish.publish_date.strftime('%B %d, %Y')}"
        else:
            publish_date = ''
        if record.kdp_product_publish and record.kdp_product_publish.status and record.kdp_product_publish.status == 'die':
            style = f'style="color : #FF5C5C"'
        else:
            style = ''
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            href = f"https://amazon.com/dp/{record.kdp_product_publish.asin}"
        else:
            href = ""
        if record.kdp_product_publish and record.kdp_product_publish.title:
            title = record.kdp_product_publish.title
        else:
            title = ""
        html = f'<span><a href={href} target="_blank" {style}>{title}</a>' \
               f'<small style="color: #565959">{publish_date}</small></span>'
        return mark_safe(html)

    def render_asin(self, value, record):
        if record.kdp_product_publish and record.kdp_product_publish.asin:
            asin = record.kdp_product_publish.asin
        else:
            asin = ''
        if record.kdp_product_publish and record.kdp_product_publish.isbn:
            isbn = record.kdp_product_publish.isbn
        else:
            isbn = ""
        html = f"{asin}<br><small>{isbn}</small>"
        return mark_safe(html)

    def render_kdp_product_publish__related_users(self, value, record):
        html = ""
        if record.kdp_product_publish:
            for user in record.kdp_product_publish.related_users.all():
                username = str(user.username).split('@')[0]
                if user.role == 'designer':
                    style = 'style="color:#FF00FF"'
                elif user.role == 'rnd':
                    style = 'style="color:#33CC33"'
                elif user.role == 'publisher':
                    style = 'style="color:#0000FF"'
                elif user.role == 'indexer':
                    style = 'style="color:#808000"'
                else:
                    style = ''
                html += f"<small {style}>{username}</small>, "
        return mark_safe(html)
