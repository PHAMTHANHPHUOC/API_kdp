from django.db.models import Case, When, Value, IntegerField
from kdp.models import KDPBookType, KDPProductPublish
from newmoon.celery import app
from newmoon.utils import send_noti_telegram
from newmoon.worker_pool import spin_up_worker_pool


def assign_prioritized_book_types(_worker_id, item_id):
    product = KDPProductPublish.objects.get(id=item_id)

    type_priority = [
        "coloring",
        "activity book",
        "how to draw",
        "one body",
        "picture book",
        "high content",
    ]

    type_order = Case(
        *[When(type__iexact=t, then=Value(i)) for i, t in enumerate(type_priority)],
        default=Value(len(type_priority)),
        output_field=IntegerField(),
    )
    book_types = KDPBookType.objects.annotate(type_order=type_order).order_by(
        "type_order"
    )

    title = product.title.split(":")[0].strip().lower()

    for book_type in book_types:
        lowered_book_type = book_type.type.lower()
        lowered_book_sub_type = book_type.sub_type.lower()

        # Coloring
        if lowered_book_type == "coloring" and any(
            term in title
            for term in [
                "coloring",
                "malbuch",
                "ausmalbuch",
                "farbbuch",
                "livre de coloriage",
            ]
        ):
            # Type: Coloring, Sub Type: Midnight
            if lowered_book_sub_type == "midnight" and any(
                term in title for term in ["midnight", "mitternacht", "minuit"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Reverse/Inverse
            if lowered_book_sub_type == "reverse" and any(
                term in title for term in ["reverse", "inverse", "umgekehrt", "inversé"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Dots Lines Spirals / Spiroglyphics
            if lowered_book_sub_type == "dots lines spirals" and any(
                term in title
                for term in ["dots lines spirals", "spiroglyphics", "linien spiralen"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Dot Marker
            if lowered_book_sub_type == "dot marker" and any(
                term in title for term in ["dot marker", "punktmaler"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Dot To Dot
            if lowered_book_sub_type == "dot to dot" and any(
                term in title for term in ["dot to dot", "punkt zu punkt"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Color By Number
            if lowered_book_sub_type == "color by number" and any(
                term in title
                for term in ["color by number", "nach zahlen", "coloriage par numéro"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Ink Tracing
            if lowered_book_sub_type == "ink tracing" and any(
                term in title for term in ["ink tracing"]
            ):
                product.book_type = book_type
                product.save()
                break

        # Activity Book
        # Type: Activity Book, Sub Type: Hidden Pictures / Hidden Object
        if lowered_book_type == "activity book":
            # Type: Activity Book, Sub Type: Craft Book
            if lowered_book_sub_type == "craft book" and any(
                term in title for term in ["birthday flag"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Hidden Pictures / Hidden Object
            if lowered_book_sub_type == "hidden pictures" and any(
                term in title
                for term in ["versteckt", "caché", "hidden picture", "hidden object"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Scissor Skill
            if lowered_book_sub_type == "scissor skill" and any(
                term in title for term in ["scissor skill"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: I Spy
            if lowered_book_sub_type == "i spy" and any(
                term in title for term in ["i spy"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Letter Tracing
            if lowered_book_sub_type == "letter tracing" and any(
                term in title for term in ["letter tracing"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Word Search
            if lowered_book_sub_type == "word search" and any(
                term in title for term in ["word search"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Sudoku
            if lowered_book_sub_type == "sudoku" and any(
                term in title for term in ["sudoku"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Spot the Difference
            if lowered_book_sub_type == "spot the difference" and any(
                term in title for term in ["spot the difference"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Activity Book, Sub Type: Mix Activity
            if lowered_book_sub_type == "mix activity" and any(
                term in title
                for term in ["activity book", "activities book", "aktivitätsbuch"]
            ):
                product.book_type = book_type
                product.save()
                break

        # How To Draw
        # Due to the number of Step-by-Step books is very small. We can safely group them with Grid.
        if lowered_book_type == "how to draw" and any(
            term in title
            for term in [
                "how to draw",
                "learn to draw",
                "wie man zeichnet",
                "comment dessiner",
                "wie man",
                "zeichnet",
            ]
        ):
            if lowered_book_sub_type == "grid":  # Type: How To Draw, Sub Type: Grid
                product.book_type = book_type
                product.save()
                break

        # Picture Book
        if lowered_book_type == "picture book":
            # Type: Picture Book, Sub Type: Photo Book
            if lowered_book_sub_type == "photo book" and any(
                term in title
                for term in [
                    "photobook",
                    "photo book",
                    "fotobuch",
                    "photobuch",
                ]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Picture Book, Sub Type: Scrapbook
            if lowered_book_sub_type == "scrapbook" and any(
                term in title for term in ["scrapbook"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Picture Book, Sub Type: Ephemera
            if lowered_book_sub_type == "ephemera" and any(
                term in title for term in ["ephemera"]
            ):
                product.book_type = book_type
                product.save()
                break

        # One Body
        if lowered_book_type == "one body":
            # Type: One Body, Sub Type: Pocket Calendar
            if lowered_book_sub_type == "pocket calendar" and any(
                term in title for term in ["pocket calendar"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Calendar
            if lowered_book_sub_type == "calendar" and any(
                term in title
                for term in [
                    "calendar",
                    "caledar",
                    "clanedar",
                    "calender",
                    "gag gift",
                    "kalender",
                    "kalendar",
                    "calendrier",
                    "カレンダー",
                ]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Password Book
            if lowered_book_sub_type == "password book" and any(
                term in title
                for term in [
                    "password book",
                    "passwort buch",
                    "password",
                    "passwork",
                ]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Planner
            if lowered_book_sub_type == "planner" and any(
                term in title for term in ["planner"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Sketchbook
            if lowered_book_sub_type == "sketchbook" and any(
                term in title
                for term in ["sketchbook", "sketch book",]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Travel Journal
            if lowered_book_sub_type == "travel journal" and any(
                term in title for term in ["travel journal"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Gratitude Journal
            if lowered_book_sub_type == "gratitude journal" and any(
                term in title for term in ["gratitude journal"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Journal
            if lowered_book_sub_type == "journal" and any(
                term in title for term in ["journal"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: One Body, Sub Type: Notebook
            if lowered_book_sub_type == "notebook" and any(
                term in title for term in ["notebook"]
            ):
                product.book_type = book_type
                product.save()
                break

        # High Content
        if lowered_book_type == "high content":
            # Type: High Content, Sub Type: Trivia Book
            if lowered_book_sub_type == "trivia book" and any(
                term in title for term in ["trivia book"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: High Content, Sub Type: Joke Book
            if lowered_book_sub_type == "joke book" and any(
                term in title for term in ["joke book"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: High Content, Sub Type: Cook Book
            if lowered_book_sub_type == "cook book" and any(
                term in title for term in ["cookbook"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: High Content, Sub Type: Would You Rather
            if lowered_book_sub_type == "would you rather" and any(
                term in title for term in ["would you rather"]
            ):
                product.book_type = book_type
                product.save()
                break


def assign_remaining_book_types(_worker_id, item_id):
    product = KDPProductPublish.objects.get(id=item_id)

    type_priority = [
        "coloring",
        "activity book",
        "how to draw",
        "one body",
        "picture book",
        "high content",
    ]

    type_order = Case(
        *[When(type__iexact=t, then=Value(i)) for i, t in enumerate(type_priority)],
        default=Value(len(type_priority)),
        output_field=IntegerField(),
    )
    book_types = KDPBookType.objects.annotate(type_order=type_order).order_by(
        "type_order"
    )

    title = product.title.split(":")[0].strip().lower()

    for book_type in book_types:
        lowered_book_type = book_type.type.lower()
        lowered_book_sub_type = book_type.sub_type.lower()

        # Coloring
        if lowered_book_type == "coloring" and any(
            term in title
            for term in [
                "coloring",
                "colouring",
                "malbuch",
                "ausmalbuch",
                "farbbuch",
                "livre de coloriage",
                "remembering",
                "couleur",
            ]
        ):
            # Type: Coloring, Sub Type: Coloring
            if lowered_book_sub_type == "coloring":
                product.book_type = book_type
                product.save()
                break

        if lowered_book_type == "coloring":
            # Type: Coloring, Sub Type: Dots Lines Spirals / Spiroglyphics
            if lowered_book_sub_type == "dots lines spirals" and any(
                term in title
                for term in ["dots lines spirals", "spiroglyphics", "linien spiralen"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Dot To Dot
            if lowered_book_sub_type == "coloring" and any(
                term in title for term in ["dot to dot", "punkt zu punkt"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Dot Marker
            if lowered_book_sub_type == "dot marker" and any(
                term in title for term in ["dot marker", "punktmaler"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Ink Tracing
            if lowered_book_sub_type == "ink tracing" and any(
                term in title for term in ["ink tracing"]
            ):
                product.book_type = book_type
                product.save()
                break

            # Type: Coloring, Sub Type: Color By Number
            if lowered_book_sub_type == "color by number" and any(
                term in title
                for term in ["color by number", "nach zahlen", "coloriage par numéro"]
            ):
                product.book_type = book_type
                product.save()
                break

        # Activity Book
        if lowered_book_type == "activity book":
            # Type: Activity Book, Sub Type: Puzzle
            if lowered_book_sub_type == "puzzle" and any(
                term in title for term in ["puzzle"]
            ):
                product.book_type = book_type
                product.save()
                break

            if lowered_book_sub_type == "mix activity" and any(
                term in title for term in ["activity"]
            ):
                product.book_type = book_type
                product.save()
                break


@app.task(name="assign_book_types", queue="hard")
def assign_book_types():
    try:
        msg = f"Assign Book Types - START"
        # send_noti_telegram(msg=msg)
        book_type_filters = {"book_type__isnull": True}

        msg = f"Assign Prioritized Book Types - START"
        # send_noti_telegram(msg=msg)
        spin_up_worker_pool(
            KDPProductPublish,
            assign_prioritized_book_types,
            book_type_filters,
        )

        msg = f"Assign Remaining Book Types - START"
        # send_noti_telegram(msg=msg)
        spin_up_worker_pool(
            KDPProductPublish,
            assign_remaining_book_types,
            book_type_filters,
        )

        msg = f"Assign Book Types - COMPLETED"
        # send_noti_telegram(msg=msg)
    except Exception as e:
        print(e)
        # send_noti_telegram(msg=f"Assign Book Types - FAILED - {e}")
