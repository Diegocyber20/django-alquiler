import logging
from django.contrib.auth.signals import user_login_failed
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from .models import Alquiler, Cliente, Pelicula, EventoDominio

# Configurar logger para auditoría
logger = logging.getLogger("auditoria")

@receiver(post_save, sender=Alquiler)
def log_creacion_alquiler(sender, instance, created, **kwargs):
    
    if created:
        msg = f"Nuevo alquiler creado: Cliente {instance.cliente.nombre} alquiló {instance.pelicula.titulo}"
        logger.info(f"NEGOCIO: {msg}")
    
        EventoDominio.objects.create(
            tipo_evento="CREACION_ALQUILER",
            descripcion=msg
        )

@receiver(post_delete, sender=Alquiler)
def restaurar_stock_y_log_eliminacion(sender, instance, **kwargs):
    
    try:
        pelicula = instance.pelicula
        pelicula.stock += 1
        pelicula.save()
        logger.info(f"STOCK: Se devolvió 1 unidad a '{pelicula.titulo}' por eliminación de alquiler.")
    except Exception as e:
        logger.error(f"ERROR STOCK: No se pudo restaurar stock: {e}")

    
    logger.info(f"ELIMINACIÓN: Alquiler ID {instance.pk} eliminado.")


@receiver(user_login_failed)
def log_login_fallido(sender, credentials, request, **kwargs):
    # Reto #68: Registrar intentos de login fallidos
    user = credentials.get('username', 'desconocido')
    ip = request.META.get('REMOTE_ADDR', 'IP oculta')
    logger.warning(f"LOGIN FALLIDO: Intento de acceso fallido para el usuario '{user}' desde la IP {ip}")
