from slugify import slugify

from kdp.models import KDPProductTag


def run():
    product_tag = ['Trivia Book', 'Photo Book', 'CookBook', 'Calendar', 'NoteBook', 'Coloring Book', 'Coloring Calendar',
                   'Hidden Picture', 'Sticker Coloring Book', 'Dot To Dot', 'Dot Markers', 'Song Lyrics Coloring Book',
                   'Reverse Coloring Book', 'Folding Surprise Coloring Book', 'Midnight Coloring Book', 'Grayscale Coloring Book',
                   'Activity Book', 'Scissor Skills Activity Book', 'Birthday Flag Book', 'StoryBook', 'How To Draw', 'Education Book']
    for tag in product_tag:
        check_exit = KDPProductTag.objects.filter(slug=slugify(tag)).first()
        if not check_exit:
            print(tag)
            KDPProductTag.objects.create(name=tag, slug=slugify(tag), description=tag)

    print('Finished !!!')
