"""Consulta pública sin sesión (F3.1 y F3.2): mapa, listado, detalle, gráficos y tablas.

**Regla de visibilidad única** (``RN-39``, ``RF-14``): todas las consultas públicas pasan por
``SqlPublicRepository`` y excluyen las estaciones *Hidden* y *Deleted* —en el mapa, el listado,
el detalle, los gráficos y las tablas—, para cualquier persona. Una estación oculta responde como
si no existiera.

No se expone nada de administración: ni credenciales, ni responsables, ni alertas internas.
"""
