class ErroDeNegocio(Exception):
    status_code = 400

    def __init__(self, detail: str):
        super().__init__(detail)
        self.detail = detail


class RequisicaoInvalida(ErroDeNegocio):
    status_code = 400


class NaoAutenticado(ErroDeNegocio):
    status_code = 401


class AcessoNegado(ErroDeNegocio):
    status_code = 403


class NaoEncontrado(ErroDeNegocio):
    status_code = 404


class Conflito(ErroDeNegocio):
    status_code = 409