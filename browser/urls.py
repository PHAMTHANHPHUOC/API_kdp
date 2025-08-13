from django.urls import include, path
from .views import list_finger_browser, create_finger_browser, import_browser_by_csv, assign_user_to_browser, \
                    export_csv_browser, bulk_edit_browser, bulk_delete_browser, sync_finger, sync_user_status,\
                    background_sync_all_user,  background_sync_user, sync_all_user_status,\
                    import_finger_status, bulk_delete_assign_user_to_browser, bulk_delete_browser_tag, get_info_browser,\
                    update_browser, delete_browser, delete_finger_empty, update_finger_ggsheets,convert_filter_to_id

app_name = "browser"

urlpatterns = [
    path('fingers/', view=list_finger_browser, name="list_finger"),
    path('fingers/create', view=create_finger_browser, name="create_finger"),
    path('fingers/csv', view=import_browser_by_csv, name="import_browser_by_csv"),
    path('assign_user_to_browser', view=assign_user_to_browser, name="assign_user_to_browser"),
    path('export_csv_browser', view=export_csv_browser, name="export_csv_browser"),
    path('bulk_edit_browser', view=bulk_edit_browser, name="bulk_edit_browser"),
    path('bulk_delete_browser', view=bulk_delete_browser, name="bulk_delete_browser"),
    path('sync_finger', view=sync_finger, name="sync_finger"),
    path('sync_user_status', view=sync_user_status, name="sync_user_status"),
    path('background_sync_all_user', view=background_sync_all_user, name="background_sync_all_user"),
    path('background_sync_user', view=background_sync_user, name="background_sync_user"),
    path('sync_all_user_status', view=sync_all_user_status, name="sync_all_user_status"),
    path('import_finger_status', view=import_finger_status, name="import_finger_status"),
    path('bulk_delete_assign_user', view=bulk_delete_assign_user_to_browser, name="bulk_delete_assign_user"),
    path('bulk_delete_browser_tag', view=bulk_delete_browser_tag, name="bulk_delete_browser_tag"),
    path('get_info_browser', view=get_info_browser, name="get_info_browser"),
    path('update_browser', view=update_browser, name="update_browser"),
    path('delete_browser', view=delete_browser, name="delete_browser"),
    # path('delete_finger_empty', view=delete_finger_empty, name="delete_finger_empty"),
    path('update_finger_ggsheets', view=update_finger_ggsheets, name="update_finger_ggsheets"),
    path('fingers/convert_filter_to_id', view=convert_filter_to_id, name="convert_filter_to_id"),
]
