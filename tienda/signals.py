import logging

from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Alquiler, Cliente, Pelicula

# Configurar logger para auditoría
logger = logging.getLogger("auditoria")

@receiver(post_delete, sender=Pelicula)
@receiver(post_delete, sender=Cliente)
@receiver(post_delete, sender=Alquiler)
def log_eliminacion(sender, instance, **kwargs):
    # Reto #74: Señal post_delete para auditoría
    logger.info(f"ELIMINACIÓN: {sender.__name__} con ID {instance.pk} ha sido eliminado. Representación: {instance}")
