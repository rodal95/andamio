"""Cómo se dividen en páginas las listas de la API (config/settings.py la usa para todas).

    GET /api/productos/              los primeros 20
    GET /api/productos/?page=2       los 20 siguientes
    GET /api/productos/?page_size=50 de a 50 (como mucho, 100)

La respuesta trae cuántos hay en total y las direcciones de la página siguiente y la anterior:
    {"count": 57, "next": ".../?page=2", "previous": null, "results": [...]}
"""

from rest_framework.pagination import PageNumberPagination


class Paginacion(PageNumberPagination):
    page_size = 20
    # Quien usa la API puede pedir páginas más grandes con ?page_size=, pero no más de 100:
    # así nadie descarga la tabla entera de un saque.
    page_size_query_param = "page_size"
    max_page_size = 100
