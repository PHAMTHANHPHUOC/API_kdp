from django.urls import path

from .views import (
    cal_mail_service_stats,
    check_proxy_status_view,
    list_info_service,
    list_proxy_service,
    list_supplier,
    list_mail_service,
    import_info_to_sheets,
    import_status,
    import_supplier_to_sheets,
    import_mail_to_sheets,
    import_proxy_to_sheets,
    bulk_edit_mail,
    bulk_edit_proxy,
    bulk_edit_info,
    bulk_edit_supplier,
    create_supplier,
    bulk_delete_mail,
    replace_proxy_from_sheet,
    replace_status,
    export_csv_proxy_with_filter,
    delete_proxy,
    resources_mails_export_csv_view,
    scan_proxy_info_view,
    update_proxy,
    get_info_proxy,
    bulk_delete_proxy,
)

app_name = "resources"

urlpatterns = [
    # Info
    path("info/", view=list_info_service, name="list_info_service"),
    path("info/import", view=import_info_to_sheets, name="import_info"),
    path("info/bulk_edit", view=bulk_edit_info, name="bulk_edit_info"),
    
    # Proxy
    path("proxy/", view=list_proxy_service, name="list_proxy_service"),
    path("proxy/import_proxy", view=import_proxy_to_sheets, name="import_proxy"),
    path("proxy/replace_proxy", view=replace_proxy_from_sheet, name="replace_proxy"),
    path("proxy/bulk_edit", view=bulk_edit_proxy, name="bulk_edit_proxy"),
    path("proxy/export_csv", view=export_csv_proxy_with_filter, name="export_csv_proxy_with_filter"),
    path("proxy/delete_proxy", view=delete_proxy, name="delete_proxy"),
    path("proxy/update_proxy", view=update_proxy, name="update_proxy"),
    path("proxy/get_info_proxy", view=get_info_proxy, name="get_info_proxy"),
    path("proxy/bulk_delete_proxy", view=bulk_delete_proxy, name="bulk_delete_proxy"),
    path("proxy/check_proxy_status", view=check_proxy_status_view, name="check_proxy_status"),
    path("proxy/scan_proxy_info", view=scan_proxy_info_view, name="scan_proxy_info"),
    
    # Supplier
    path("supplier/", view=list_supplier, name="list_supplier"),
    path("supplier/import", view=import_supplier_to_sheets, name="import_supplier"),
    path("supplier/create", view=create_supplier, name="create_supplier"),
    path("supplier/bulk_edit", view=bulk_edit_supplier, name="bulk_edit_supplier"),
    
    # Mail
    path("mail/", view=list_mail_service, name="list_mail_service"),
    path(
        "mail/cal_mail_service_stats",
        view=cal_mail_service_stats,
        name="cal_mail_service_stats",
    ),
    path("mail/import", view=import_mail_to_sheets, name="import_mail"),
    path(
        "mail/resources_mails_export_csv",
        view=resources_mails_export_csv_view,
        name="resources_mails_export_csv",
    ),
    path("mail/bulk_edit", view=bulk_edit_mail, name="bulk_edit_mail"),
    path("mail/bulk_delete", view=bulk_delete_mail, name="bulk_delete_mail"),
    path("proxy/import_status", view=import_status, name="import_status"),
    path("proxy/replace_status", view=replace_status, name="replace_status"),
]
