from django import template
import arrow


register = template.Library()


@register.simple_tag
def url_replace(request, field, value):
    dict_ = request.GET.copy()
    dict_[field] = value
    return dict_.urlencode()


@register.simple_tag
def reduce_number(value):

    try:
        num = value
        magnitude = 0
        while abs(num) >= 1000:
            magnitude += 1
            num /= 1000.0
        # add more suffixes if you need them
        if value < 1000:
            return value
        else:
            return '%.1f%s' % (num, ['', 'K', 'M', 'G', 'T', 'P'][magnitude])
    except Exception as error:
        return 0


@register.simple_tag
def reduce_datetime(value):
    d = arrow.get(value)
    # msg = post_created_at.humanize()
    # if post_created_at < arrow.now().shift(days=-15):
    #     print(post_created_at)
    #     print(arrow.now().shift(days=-15))
    #     print("bai post cu qua")
    #     msg = "bai post cu qua"
    return d.humanize()
    # return msg


@register.filter
def safe_for_vuejs(value):
    if value:
        return value.replace("[[", "").replace("]]", "")
    return ""


@register.filter('has_group')
def has_group(user, group_name):
    if user.is_superuser:
        return True
    else:
        return user.groups.filter(name__icontains=group_name).exists()

