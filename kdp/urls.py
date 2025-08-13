from django.urls import path

from .views.account import import_csv_account_kdp, bulk_edit_account_kdp, assign_user_to_account, bulk_delete_account_kdp,\
    bulk_delete_account_tag, create_account_kdp, bulk_delete_assign_user_to_account, delete_kdp_account, \
    get_info_kdp_account, import_account_kdp_status, list_kdp_account, resources_manage_accounts_export_csv_view, update_kdp_account, get_select_account, export_csv_account_client_with_filter,\
    import_kdp_to_sheets, total_status_account
from .views.account_history import list_kdp_account_history, export_csv_account_history_with_filter, \
    list_kdp_account_history_public, export_csv_account_history_public_with_filter
from .views.dashboard import (
    account_dashboard,
    get_data_chart_account_mail_scan_status_v2,
    get_data_chart_account_mail_status_v2,
    get_data_chart_calender_sold,
    get_data_chart_payment,
    get_data_chart_market,
    get_data_chart_product_type_publishing,
    get_data_chart_publishing,
    get_data_chart_sale_refund,
    get_data_chart_royalty_listing,
    get_data_chart_product_tag,
    get_data_chart_sale_and_royalty,
    get_data_chart_payment_v2,
    get_data_chart_sale_refund_royalty_v2,
    get_data_chart_market_v2,
    get_data_chart_product_type_v2,
    get_data_chart_account_status_v2,
    get_data_table_best_selling_v2,
    get_data_table_new_live_products_v2,
    get_data_table_top_product_v2,
    get_data_chart_all_sale_v2,
    get_data_chart_general_units_sold_v2,
    get_data_chart_product_tags_v2,
    get_data_chart_book_type_v2,
    product_dashboard,
    sale_dashboard,
)
from .views.dashboard_admin import dashboard_admin, get_data_chart_payment_admin, get_data_chart_sale_admin
from .views.download_sale import task_download_sale, list_download_csv
from .views.download_sale_log import list_download_sale_log, bulk_edit_download_sale_log, export_csv_download_sale_log, \
    bulk_delete_download_sale_log
from .views.email import list_kdp_email, list_email_forward, create_email_forward, get_info_email_forward, \
    update_email_forward, import_email_fw_to_sheets,\
    delete_email_forward, get_info_email, get_status_email, update_email, cal_table_email_general
from .views.manage_account import list_manage_kdp_account, bulk_edit_manage_account_kdp, bulk_delete_manage_account_kdp, \
    bulk_delete_assign_user_to_manage_account, bulk_delete_manage_account_tag, get_all_tags_kdp, \
    assign_user_to_manage_account, \
    bulk_edit_version, get_all_criteria_tags_kdp, bulk_change_bank_number, bulk_change_username, convert_filter_to_id, \
    total_status, copy_account, bulk_change_browser
from .views.sale import cal_all_kdp_sale, list_kdp_sale, cal_kdp_sale, cal_table_product_general, \
    add_related_user_sale, export_csv_product_sale_with_filter, export_csv_bank_sale_with_filter, kdp_sales_sales_export_csv_view, minus_related_user_sale
from .views.payment import cal_kdp_payment, list_kdp_payment, update_kdp_payment, get_info_kdp_payment, export_csv_payment_with_filter,\
    cal_finance_payment

from .views.payment_history import list_kdp_payment_history
from .views.product import list_kdp_product, bulk_edit_product, bulk_delete_product_tag, get_info_kdp_product, kdp_product_export_csv_view, \
    update_kdp_product, get_empty_book_type, \
    list_product_tag, create_product_tag, get_all_product_type, add_related_user, \
    minus_related_user, \
    bulk_add_related_user, bulk_minus_related_user, get_all_option_product
from .views.team import bulk_kdp_team, list_kdp_team, detail_kdp_team, update_kdp_team, get_info_kdp_team, delete_member_kdp_team,\
    get_user_in_team, list_team
from .views.customer_care import list_kdp_customer_care, create_care_account_history, create_care_payment_history
from .views.product_publish import create_book_type, create_niche, delete_book_type, delete_niche, get_all_book_types, get_all_niches, get_all_product_tags, get_info_book_type, get_info_niche, import_product_info, list_author, list_book_type, list_kdp_product_publish, get_info_kdp_product_publish, list_niche, update_book_type, update_kdp_product_publish, \
    bulk_edit_product_publish, bulk_delete_product_publish_tag, cal_status_product_publish, \
    kdp_products_products_export_csv_view, update_niche
from .views.download_product import list_download_csv_product, task_download_product
from .views.product_publish_history import list_product_publish_history
from .views.report_publishing import report_publishing, get_data_chart_used_date,get_data_chart_status_account
from .views.personal_report import personal_report, cal_chart_personal_report, personal_report_admin, get_data_table_top_member
app_name = "kdp"

urlpatterns = [
    # Account
    path('account/', view=list_kdp_account, name="list_account"),
    path("account/export_csv_account_client_with_filter", view=export_csv_account_client_with_filter, name="export_csv_account_client_with_filter"),
    path('account/bulk_kdp_team', view=bulk_kdp_team, name="bulk_kdp_team"),
    path('account/total_status_account', view=total_status_account, name="total_status_account"),
    path('create_account_kdp/', view=create_account_kdp, name="create_account_kdp"),
    path('bulk_edit_account/', view=bulk_edit_account_kdp, name='bulk_edit_account'),
    path('assign_user_to_account/', view=assign_user_to_account, name='assign_user_to_account'),
    path('import_account_kdp/', view=import_csv_account_kdp, name='import_account_kdp'),
    path('bulk_delete_account_kdp/', view=bulk_delete_account_kdp, name='bulk_delete_account'),
    path('bulk_delete_assign_user/', view=bulk_delete_assign_user_to_account, name="bulk_delete_assign_user"),
    path('import_account_kdp_status/', view=import_account_kdp_status, name="import_account_kdp_status"),
    path('get_all_tags_kdp', view=get_all_tags_kdp, name="get_all_tags_kdp"),
    path('get_all_criteria_tags_kdp', view=get_all_criteria_tags_kdp, name="get_all_criteria_tags_kdp"),
    path('create_care_history', view=create_care_account_history, name="create_care_history"),
    path('get_select_account/', view=get_select_account, name="get_select_account"),
    path('bulk_edit_version/', view=bulk_edit_version, name="bulk_edit_version"),
    path('bulk_delete_account_tag/', view=bulk_delete_account_tag, name="bulk_delete_account_tag"),
    path('get_info_kdp_account/', view=get_info_kdp_account, name="get_info_kdp_account"),
    path('update_kdp_account/', view=update_kdp_account, name="update_kdp_account"),
    path('delete_kdp_account/', view=delete_kdp_account, name="delete_kdp_account"),
    path('import_kdp_to_sheets/', view=import_kdp_to_sheets, name="import_kdp_to_sheets"),

    # Manage Account
    path('manage_account/', view=list_manage_kdp_account, name="list_manage_account"),
    path('manage_account/bulk_assign_user', view=assign_user_to_manage_account, name="assign_user_to_manage_account"),
    path('manage_account/bulk_edit_account', view=bulk_edit_manage_account_kdp, name="bulk_edit_manage_account_kdp"),
    path('manage_account/bulk_delete_account', view=bulk_delete_manage_account_kdp, name="bulk_delete_manage_account_kdp"),
    path('manage_account/bulk_delete_assign', view=bulk_delete_assign_user_to_manage_account, name="bulk_delete_assign_user_to_manage_account"),
    path('manage_account/bulk_delete_tags', view=bulk_delete_manage_account_tag, name="bulk_delete_manage_account_tag"),
    path('manage_account/bulk_change_bank_number', view=bulk_change_bank_number, name="bulk_change_bank_number"),
    path('manage_account/bulk_change_username', view=bulk_change_username, name="bulk_change_username"),
    path('manage_account/convert_filter_to_id', view=convert_filter_to_id, name="convert_filter_to_id"),
    path('manage_account/total_status', view=total_status, name="total_status"),
    path('manage_account/copy_account', view=copy_account, name="copy_account"),
    path('manage_account/bulk_change_browser', view=bulk_change_browser, name="bulk_change_browser"),
    path("manage_account/resources_manage_accounts_export_csv", view=resources_manage_accounts_export_csv_view, name="resources_manage_accounts_export_csv"),

    # Download sale
    path('download_sale/', view=list_download_csv, name="list_download_sale"),
    path('task_download_sale/', view=task_download_sale, name="task_download_sale"),

    # Sale
    path('list_kdp_sale/', view=list_kdp_sale, name="list_kdp_sale"),
    path('cal_kdp_sale/', view=cal_kdp_sale, name="cal_kdp_sale"),
    path('cal_all_kdp_sale/', view=cal_all_kdp_sale, name="cal_all_kdp_sale"),
    path('sale/cal_table_product_general', view=cal_table_product_general, name="cal_table_product_general"),
    path('sale/add_related_user', view=add_related_user_sale, name="add_related_user_sale"),
    path('sale/minus_related_user', view=minus_related_user_sale, name="minus_related_user_sale"),
    path('sale/kdp_sales_sales_export_csv', view=kdp_sales_sales_export_csv_view, name="kdp_sales_sales_export_csv"),
    path('sale/export_csv_product_sale_with_filter', view=export_csv_product_sale_with_filter, name="export_csv_product_sale_with_filter"),
    path('sale/export_csv_bank_sale_with_filter', view=export_csv_bank_sale_with_filter, name="export_csv_bank_sale_with_filter"),

    # Payment
    path('list_kdp_payment/', view=list_kdp_payment, name="list_kdp_payment"),
    path('list_kdp_payment/get_info_kdp_payment', view=get_info_kdp_payment, name="get_info_kdp_payment"),
    path('list_kdp_payment/update_kdp_payment', view=update_kdp_payment, name="update_kdp_payment"),
    path('list_kdp_payment_history/', view=list_kdp_payment_history, name="list_kdp_payment_history"),
    path('cal_kdp_payment/', view=cal_kdp_payment, name="cal_kdp_payment"),
    path('care_payment', view=create_care_payment_history, name="create_care_payment_history"),

    # Finance
    path('cal_finance_payment/', view=cal_finance_payment, name="cal_finance_payment"),

    # Product
    path('list_kdp_product/', view=list_kdp_product, name="list_kdp_product"),
    path('bulk_edit_product/', view=bulk_edit_product, name="bulk_edit_product"),
    path('get_info_kdp_product/', view=get_info_kdp_product, name="get_info_kdp_product"),
    path('update_kdp_product/', view=update_kdp_product, name="update_kdp_product"),
    path('get_all_product_type/', view=get_all_product_type, name="get_all_product_type"),
    path('add_related_user/', view=add_related_user, name="add_related_user"),
    path('minus_related_user/', view=minus_related_user, name="minus_related_user"),
    path('bulk_add_related_user/', view=bulk_add_related_user, name="bulk_add_related_user"),
    path('bulk_minus_related_user/', view=bulk_minus_related_user, name="bulk_minus_related_user"),
    path('get_all_option_product/', view=get_all_option_product, name="get_all_option_product"),
    path('get_empty_book_type/', view=get_empty_book_type, name="get_empty_book_type"),
    path('kdp_product_export_csv/', view=kdp_product_export_csv_view, name="kdp_product_export_csv"),

    # Dashboard
    path('sale_dashboard/', view=sale_dashboard, name="sale_dashboard"),
    path('product_dashboard/', view=product_dashboard, name="product_dashboard"),
    path('account_dashboard/', view=account_dashboard, name="account_dashboard"),
    path('dashboard/get_data_chart_royalty_listing', view=get_data_chart_royalty_listing, name="get_data_chart_royalty_listing"),
    path('dashboard/get_data_chart_sale_refund', view=get_data_chart_sale_refund, name="get_data_chart_sale_refund"),
    path('dashboard/get_data_chart_calender_sold', view=get_data_chart_calender_sold, name="get_data_chart_calender_sold"),
    path('dashboard/get_data_chart_product_tag', view=get_data_chart_product_tag, name="get_data_chart_product_tag"),
    path('dashboard/get_data_chart_payment', view=get_data_chart_payment, name="get_data_chart_payment"),
    path('dashboard/get_data_chart_market', view=get_data_chart_market, name="get_data_chart_market"),
    path('dashboard/get_data_chart_sale_royalty', view=get_data_chart_sale_and_royalty, name="get_data_chart_sale_and_royalty"),
    path('dashboard_admin/', view=dashboard_admin, name="dashboard_admin"),
    path('dashboard_admin/payment', view=get_data_chart_payment_admin, name="get_data_chart_payment_admin"),
    path('dashboard_admin/sale', view=get_data_chart_sale_admin, name="get_data_chart_sale_admin"),
    path('dashboard_admin/general_units_sold', view=get_data_chart_general_units_sold_v2, name="get_data_chart_general_units_sold_v2"),

    # Report
    path('report/payment', view=get_data_chart_payment_v2, name="report_payment"),
    path('report/sale_refund_royalty', view=get_data_chart_sale_refund_royalty_v2, name="report_sale_refund_royalty"),
    path('report/market', view=get_data_chart_market_v2, name="report_market"),
    path('report/product_type', view=get_data_chart_product_type_v2, name="report_product_type"),
    path('report/account_status', view=get_data_chart_account_status_v2, name="report_account_status"),
    path('report/account_mail_status', view=get_data_chart_account_mail_status_v2, name="report_account_mail_status"),
    path('report/account_mail_scan_status', view=get_data_chart_account_mail_scan_status_v2, name="report_account_mail_scan_status"),
    path('report/best_selling', view=get_data_table_best_selling_v2, name="report_best_selling"),
    path('report/new_live_products', view=get_data_table_new_live_products_v2, name="report_new_live_products"),
    path('report/top_product', view=get_data_table_top_product_v2, name="report_top_product"),
    path('report/sale_all_team', view=get_data_chart_all_sale_v2, name="report_sale_all_team"),
    path('report/product_tags', view=get_data_chart_product_tags_v2, name="report_product_tags"),
    path('report/book_type', view=get_data_chart_book_type_v2, name="report_book_type"),
    path('report/product_status', view=get_data_chart_publishing, name="get_data_chart_publishing"),
    path('report/product_book_type', view=get_data_chart_product_type_publishing, name="get_data_chart_product_type_publishing"),
    

    # History Account
    path('account/history/', view=list_kdp_account_history, name="list_account_history"),
    path("account_history/export_csv_account_history_with_filter", view=export_csv_account_history_with_filter, name="export_csv_account_history_with_filter"),
    path('account/history_public/', view=list_kdp_account_history_public, name="list_kdp_account_history_public"),
    path("account_history/export_csv_account_history_public_with_filter", view=export_csv_account_history_public_with_filter, name="export_csv_account_history_public_with_filter"),

    # Product Tag
    path('bulk_delete_product_tag/', view=bulk_delete_product_tag, name="bulk_delete_product_tag"),
    path('list_product_tag/', view=list_product_tag, name="list_product_tag"),
    path('create_product_tag/', view=create_product_tag, name="create_product_tag"),
    path('get_all_product_tags/', view=get_all_product_tags, name="get_all_product_tags"),

    # Niche
    path('list_niche/', view=list_niche, name="list_niche"),
    path('create_niche/', view=create_niche, name="create_niche"),
    path('get_all_niches/', view=get_all_niches, name="get_all_niches"),
    path('get_info_niche/', view=get_info_niche, name="get_info_niche"),
    path('update_niche/', view=update_niche, name="update_niche"),
    path('delete_niche/', view=delete_niche, name="delete_niche"),
    
    # Book Types
    path('list_book_type/', view=list_book_type, name="list_book_type"),
    path('create_book_type/', view=create_book_type, name="create_book_type"),
    path('get_all_book_types/', view=get_all_book_types, name="get_all_book_types"),
    path('get_info_book_type/', view=get_info_book_type, name="get_info_book_type"),
    path('update_book_type/', view=update_book_type, name="update_book_type"),
    path('delete_book_type/', view=delete_book_type, name="delete_book_type"),
    
    # Book Types
    path('list_author/', view=list_author, name="list_author"),

    # Download Sale log
    path('list_download_sale_log/', view=list_download_sale_log, name="list_download_sale_log"),
    path('bulk_edit_download_sale_log/', view=bulk_edit_download_sale_log, name="bulk_edit_download_sale_log"),
    path('export_csv_download_sale_log/', view=export_csv_download_sale_log, name="export_csv_download_sale_log"),
    path('export_csv_payment/', view=export_csv_payment_with_filter, name="export_csv_payment"),
    path('bulk_delete_download_sale_log/', view=bulk_delete_download_sale_log, name="bulk_delete_download_sale_log"),

    # Email
    path('list_kdp_email/', view=list_kdp_email, name="list_kdp_email"),
    path('list_kdp_email/get_info_email', view=get_info_email, name="get_info_email"),
    path('list_kdp_email/get_status_email', view=get_status_email, name="get_status_email"),
    path('list_kdp_email/update_email', view=update_email, name="update_email"),
    path('list_kdp_email/cal_table_email_general', view=cal_table_email_general, name="cal_table_email_general"),

    # Email Forward
    path('list_email_forward/', view=list_email_forward, name="list_email_forward"),
    path('create_email_forward/', view=create_email_forward, name="create_email_forward"),
    path('list_email_forward/get_info', view=get_info_email_forward, name="get_info_email_forward"),
    path('list_email_forward/update_info', view=update_email_forward, name="update_email_forward"),
    path('list_email_forward/delete_info', view=delete_email_forward, name="delete_email_forward"),
    path('list_email_forward/import_email_fw_to_sheets', view=import_email_fw_to_sheets, name="import_email_fw_to_sheets"),

    # Team
    path('kdp_team/', view=list_kdp_team, name="list_kdp_team"),
    path('kdp_team/detail_kdp_team', view=detail_kdp_team, name="detail_kdp_team"),
    path('kdp_team/info_kdp_team', view=get_info_kdp_team, name="get_info_kdp_team"),
    path('kdp_team/update_kdp_team', view=update_kdp_team, name="update_kdp_team"),
    path('kdp_team/delete_member', view=delete_member_kdp_team, name="delete_member_kdp_team"),
    path('kdp_team/get_user', view=get_user_in_team, name="get_user_in_team"),
    path('kdp_team/list_team', view=list_team, name="list_team"),

    # Customer Care
    path('customer_care/', view=list_kdp_customer_care, name="list_kdp_customer_care"),

    # Product Publish
    path('product_publish/', view=list_kdp_product_publish, name="list_product_publish"),
    path('info_product_publish/', view=get_info_kdp_product_publish, name="get_info_product_publish"),
    path('update_product_publish/', view=update_kdp_product_publish, name="update_product_publish"),
    path('bulk_edit_product_publish/', view=bulk_edit_product_publish, name="bulk_edit_product_publish"),
    path('bulk_delete_product_publish_tag/', view=bulk_delete_product_publish_tag, name="bulk_delete_product_publish_tag"),
    path('cal_status_product_publish/', view=cal_status_product_publish, name="cal_status_product_publish"),
    path('kdp_products_products_export_csv/', view=kdp_products_products_export_csv_view, name="kdp_products_products_export_csv"),
    path('import_product_info/', view=import_product_info, name="import_product_info"),

    # Download Product
    path('download_product/', view=list_download_csv_product, name="list_download_product"),
    path('task_download_product/', view=task_download_product, name="task_download_product"),

    # Product Publish History
    path('list_product_publish_history/', view=list_product_publish_history, name="list_product_publish_history"),

    # Report Publishing
    path('report_publishing/', view=report_publishing, name="report_publishing"),
    path('report_publishing/chart_used_date', view=get_data_chart_used_date, name="get_data_chart_used_date"),
    path('report_publishing/chart_status_account', view=get_data_chart_status_account, name="get_data_chart_status_account"),

    # Report Personal
    path('report_personal/admin', view=personal_report_admin, name="personal_report_admin"),
    path('report_personal/', view=personal_report, name="personal_report"),
    path('report_personal/chart_sale', view=cal_chart_personal_report, name="cal_chart_personal_report"),
    path('report_personal/table_top_member', view=get_data_table_top_member, name="table_top_member"),

]
