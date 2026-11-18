"""Generación de archivos CSV y JSON para descarga (F3.3, V-05).

Solo incluye datos de estaciones visibles (RN-39): nunca *Hidden* ni *Deleted*. El estado de cada
generación vive en la base de datos (tabla ``descarga``); el archivo vive en disco 12 horas.
"""
