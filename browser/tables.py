from django_tables2 import tables, Column
from .models import FingerBrowser
from django.utils.html import mark_safe, format_html, escape


class FingerBrowserTable(tables.Table):
    edit_column = Column(empty_values=(), verbose_name='Edit')

    class Meta:
        model = FingerBrowser
        fields = ('id', 'profile_name', 'webgl', 'proxy_type', 'tags', 'note', 'created_at', 'assigned_users',
                  'edit_column')

    def render_profile_name(self, value, record):
        html = f"<i class=\"fab fa-{record.browser_type.lower()}\"></i> | {value} <br/> <small style='color:grey;'>{record.firebase_id}</small> "
        return mark_safe(html)

    def render_edit_column(self, value, record):
        html = '<div class="btn-group mr-2" role="group">'
        # if self.request.user.role == "leader" or self.request.user.is_superuser:
        html += f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
                    @click="openEditBrowserModal(\'{record.id }\')" > \
                        <i class="fa fa-fw fa-pencil-alt"></i> \
                    </a> ' \
                    f'<a href="javascript:void(0)" class="btn btn-sm btn-trash btn-icon-only" \
                    @click="deleteBrowser(\'{record.id}\', \'{record.id}\')"><i class="fas fa-trash-alt"></i></a>'
        # else:
        #     html = f'<a href="javascript:void(0)" class="btn btn-sm btn-pencil btn-icon-only" \
        #             @click="openEditBrowserModal(\'{record.id}\')" > \
        #                 <i class="fa fa-fw fa-pencil-alt"></i> '
        html += "</div>"
        return mark_safe(html)

    def render_tags(self, value, record):
        html = ""
        for tag in record.tags.all():
            html += f"<small>{tag.name}</small>, <br/>"
        return mark_safe(html)

    def render_assigned_users(self, value, record):
        html = ""
        for user in record.assigned_users.all():
            if user == record.user:
                html += f"<small class='text-primary'><strong>{user.username}</strong></small>, <br/>"
            else:
                html += f"<small>{user.username}</small>, <br/>"

        return mark_safe(html)

    def render_proxy_type(self, value, record):
        html = f"{value}|{record.proxy_ip}"
        return mark_safe(html)
