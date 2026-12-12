"""Plantilla de plugin `paginas_amarillas_*` para sos_email.py.

Demostración inofensiva: solo aporta CONTEXTO al mensaje SOS.
Copia este archivo como paginas_amarillas_mi_contexto.py y sustituye el
cuerpo de get_sos_context() por tus datos (p. ej. el último negocio que
consultaste). Nunca uses un plugin para fijar destinatarios masivos o
raspados: sos_email.py ignora cualquier clave 'recipients'.
"""


def get_sos_context() -> dict:
    return {
        "ejemplo_plugin": "activo",
        "nota": "sustituye esto por el contexto de tu script paginas_amarillas_*",
    }
