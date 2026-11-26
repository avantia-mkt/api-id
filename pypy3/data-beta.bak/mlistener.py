import mlogging
import logging
from keycustomers import claves
import falcon


class AbstractListener(object):
    """ Listens to requests to '/find' path """

    def __init__(self, logger_name="undefined"):
        self.logger_name = logger_name
        # mlogging.setup_logger(logger_name, 'logs/{}/{}.stdout'.format(logger_name, logger_name))
