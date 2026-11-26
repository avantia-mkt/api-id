class Process(object):
    """ Abstract Process Class, execute(self,req,resp) must be implemented """

    def __init__(self):
        pass

    def execute(self, data, idtrans):
        raise NotImplementedError("Should have implemented this")

