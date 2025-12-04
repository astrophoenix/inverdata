import time
from functools import wraps

def medir_tiempo(nombre=None):
    def decorador(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            inicio = time.time()
            resultado = func(*args, **kwargs)
            fin = time.time()
            print(f"⏱️ [{nombre or func.__name__}] Tiempo de ejecución: {fin - inicio:.4f} segundos")
            return resultado
        return wrapper
    return decorador