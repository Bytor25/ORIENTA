"""Formatos del mensaje MQTT por estación (F2.5, V-27).

Cada estación puede publicar un JSON distinto (por ejemplo, una estación casera).
Un **formato** dice dónde está cada dato dentro del JSON; la plataforma lo
convierte al mensaje normalizado del contrato (``contracts/mqtt``) y desde ahí todo
es igual para datos simulados, reales y de cualquier formato.

Las rutas usan una sintaxis simple y acotada (``a.b[0].c``): no hay comodines,
filtros ni evaluación de código (``RQ-130``).
"""
