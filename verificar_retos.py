import os
import django
import sys
import time

# Configurar Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alquiler_site.settings')
django.setup()

from tienda.models import Categoria, Pelicula, Cliente, Alquiler, HistorialPrecioPelicula
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.sessions.middleware import SessionMiddleware
from django.test import RequestFactory
from tienda.views import AlquilerCreateView

def verificar():
    print("--- INICIANDO VERIFICACIÓN DE RETOS ---")
    
    # Datos base
    cat = Categoria.objects.create(nombre="Verificacion")
    cli = Cliente.objects.create(nombre="Prueba", email="prueba@verificar.com")
    pel = Pelicula.objects.create(titulo="Test", anio=2026, categoria=cat, precio_alquiler=10)
    
    # 1. Reto 77: Historial de Precios
    print("[Reto 77] Historial de Precios: ", end="")
    pel.precio_alquiler = 20
    pel.save()
    if pel.historial_precios.count() == 2: # Inicial + cambio
        print("OK (Se registraron los cambios)")
    else:
        print(f"ERROR (Esperados 2 registros, hay {pel.historial_precios.count()})")

    # 2. Reto 22: Validación de Título (strip)
    print("[Reto 22] Validación Título (espacios): ", end="")
    p_fail = Pelicula(titulo="   ", anio=2026, categoria=cat, precio_alquiler=5)
    try:
        p_fail.full_clean()
        print("ERROR (Permitió título vacío)")
    except ValidationError:
        print("OK (Bloqueó título con espacios)")

    # 3. Reto 5 y 76: Fecha Pago e Idempotencia
    print("[Reto 5 y 76] Pago e Idempotencia: ", end="")
    alq = Alquiler.objects.create(cliente=cli, pelicula=pel)
    alq.marcar_pagado()
    fecha1 = alq.fecha_pago
    if alq.pagado and fecha1:
        # Probar idempotencia (pagar de nuevo no debería romper nada)
        alq.marcar_pagado()
        if alq.fecha_pago == fecha1:
            print("OK (Fecha registrada y pago idempotente)")
        else:
            print("ERROR (La fecha de pago cambió)")
    else:
        print("ERROR (No se registró la fecha de pago)")

    # 4. Reto 74: Señal de Auditoría
    print("[Reto 74] Señal de Auditoría (post_delete): ", end="")
    alq.delete()
    time.sleep(1) # Esperar a que el log se escriba
    log_path = os.path.join('logs', 'auditoria.log')
    if os.path.exists(log_path):
        with open(log_path, 'r') as f:
            if "ELIMINACIÓN: Alquiler" in f.read():
                print("OK (Se registró la eliminación en el log)")
            else:
                print("ERROR (Log vacío o sin el mensaje)")
    else:
        print("ERROR (No existe el archivo de log)")

    # 5. Retos 95 y 96: Logging y Settings
    print("[Retos 95 y 96] Estructura de Logs y Settings: ", end="")
    if os.path.exists(os.path.join('alquiler_site', 'settings', 'base.py')) and os.path.exists('logs'):
        print("OK (Estructura correcta)")
    else:
        print("ERROR (Faltan archivos o carpetas)")

    # 6. Reto 67: Protección de Tasa
    print("[Reto 67] Protección de Tasa (Anti-spam): ", end="")
    factory = RequestFactory()
    request = factory.post(reverse_lazy('alquiler_create'), {'cliente': cli.id, 'pelicula': pel.id})
    # Simular sesión
    middleware = SessionMiddleware(lambda r: None)
    middleware.process_request(request)
    request.session.save()
    
    view = AlquilerCreateView()
    view.request = request
    # Primer envío
    view.post(request)
    # Segundo envío inmediato
    response = view.post(request)
    if response.status_code == 200: # Retorna el form con error en vez de redireccionar
        print("OK (Detectó envío duplicado)")
    else:
        print(f"ERROR (Permitió duplicado. Status: {response.status_code})")

from django.urls import reverse_lazy

if __name__ == "__main__":
    verificar()
