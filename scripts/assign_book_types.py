from kdp.models import KDPProductPublish
from kdp.tasks.book_type import assign_prioritized_book_types, assign_remaining_book_types
from newmoon.worker_pool import spin_up_worker_pool


def run():
    all_book_type_filters = {}
    spin_up_worker_pool(
        KDPProductPublish,
        assign_prioritized_book_types,
        all_book_type_filters,
        max_num_workers=4,
    )

    remaining_book_type_filters = {
        "book_type__isnull": True
    }
    spin_up_worker_pool(
        KDPProductPublish,
        assign_remaining_book_types,
        remaining_book_type_filters,
        max_num_workers=4,
    )
