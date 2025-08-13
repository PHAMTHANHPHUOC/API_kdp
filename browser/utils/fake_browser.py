import io
import random
import string
from .gpu import list_gpu


screen_demensions = [
    {
        'width': 1280,
        'height': 800,
        'baseWidth': 1000,
        'baseHeight': 600,
    },
    {
        'width': 1360,
        'height': 768,
        'baseWidth': 1100,
        'baseHeight': 500,
    },
    {
        'width': 1366,
        'height': 768,
        'baseWidth': 1100,
        'baseHeight': 500,
    },
    {
        'width': 1440,
        'height': 900,
        'baseWidth': 1200,
        'baseHeight': 700,
    },
    {
        'width': 1600,
        'height': 900,
        'baseWidth': 1400,
        'baseHeight': 700,
    },
    {
        'width': 1680,
        'height': 1050,
        'baseWidth': 1400,
        'baseHeight': 800,
    },
    {
        'width': 1920,
        'height': 1080,
        'baseWidth': 1700,
        'baseHeight': 800,
    },
    {
        'width': 2560,
        'height': 1440,
        'baseWidth': 2300,
        'baseHeight': 1200,
    }
]


def get_random_alphanumeric_string(length):
    letters_and_digits = string.ascii_letters + string.digits
    result_str = ''.join((random.choice(letters_and_digits) for i in range(length)))
    return result_str.lower()


def get_random_json_canvas():
    return {'r': random.randint(-5, 4), 'g': random.randint(-5, 4), 'b': random.randint(-5, 4),
            'a': random.randint(-5, 4)}


def create_fake_finger():
    browser_config = {}
    browser_config['screenDemension'] = random.choice(screen_demensions)
    browser_config['randomWidth'] = random.randint(0, 200)
    browser_config['randomHeight'] = random.randint(0, 200)
    browser_config['group1'] = get_random_alphanumeric_string(64)
    browser_config['group2'] = get_random_alphanumeric_string(64)
    browser_config['device1'] = get_random_alphanumeric_string(64)
    browser_config['device2'] = get_random_alphanumeric_string(64)
    browser_config['device3'] = get_random_alphanumeric_string(64)
    # browserConfig['canvas'] = get_random_json_canvas()

    # fake GPU
    R6408 = [128, 192, 256]
    test_gpu = list_gpu[random.randint(0, len(list_gpu))]

    data_fake_json = {
        'group1': browser_config['group1'],
        'group2': browser_config['group2'],
        'device1': browser_config['device1'],
        'device2': browser_config['device2'],
        'device3': browser_config['device3'],
        'DanaFP.webgl.GPU': test_gpu,
        'DanaFP.webgl.Random': str(random.randint(0, 100)),
        'DanaFP.webgl.R6408': str(random.randint(6400, 6420)),
        'DanaFP.webgl.R35661': str(R6408[random.randint(0, len(R6408) - 1)]),
        'DanaFP.webgl.R36349': str(random.randint(9, 12))
    }
    # 'canvas': browserConfig['canvas']}
    return data_fake_json
