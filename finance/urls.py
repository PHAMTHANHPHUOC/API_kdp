from django.urls import path
from .views import finance_banks_export_csv_view, list_service, service_create, list_transaction, transaction_import, assign_user_to_service, \
    edit_service, list_bank, list_upload, transaction_do_upload, bulk_delete_upload, transaction_analyze,\
    get_match_kdp_payment, cal_transaction, approve_kdp_payment_for_transaction, transaction_approve, \
    cal_transaction_for_team, get_info_receiving_bank, finance_transactions_export_csv_view, update_receiving_bank


app_name = "finance"


urlpatterns = [
    path('services/', view=list_service, name="list_service"),
    path('service_create/', view=service_create, name="service_create"),
    path('service_assign/', view=assign_user_to_service, name="assign_user_to_service"),
    path('services/update/<int:id>', view=edit_service, name="edit_service"),
    path('transactions/', view=list_transaction, name="list_transaction"),
    path('transactions/bulk_delete_upload', view=bulk_delete_upload, name="bulk_delete_upload"),
    path('transaction_uploads/', view=list_upload, name="list_upload"),
    path('transaction_import/', view=transaction_import, name="transaction_import"),
    path('transaction_do_upload/', view=transaction_do_upload, name="do_upload"),
    path('cal_transaction/', view=cal_transaction, name="cal_transaction"),
    path('cal_transaction_for_team/', view=cal_transaction_for_team, name="cal_transaction_for_team"),
    path('banks/', view=list_bank, name="list_bank"),
    path('transaction_analyze/', view=transaction_analyze, name="transaction_analyze"),
    path('get_match_kdp_payment/<str:id>/<str:day>/<str:amount>', view=get_match_kdp_payment, name='get_match_kdp_payment'),
    path('approve_kdp_payment_for_transaction/', view=approve_kdp_payment_for_transaction, name='approve_kdp_payment_for_transaction'),
    path('transaction_approve/', view=transaction_approve, name="transaction_approve"),
    path('get_info_receiving_bank/', view=get_info_receiving_bank, name="get_info_receiving_bank"),
    path('update_receiving_bank/', view=update_receiving_bank, name="update_receiving_bank"),
    path('finance_transactions_export_csv/', view=finance_transactions_export_csv_view, name="finance_transactions_export_csv"),
    path('finance_banks_export_csv/', view=finance_banks_export_csv_view, name="finance_banks_export_csv"),
]
