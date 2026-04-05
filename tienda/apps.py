from django.apps import AppConfig
from django.core.checks import Error, register

class TiendaConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tienda'

    def ready(self):
        import tienda.signals
        
        
        @register()
        def check_stock_config(app_configs, **kwargs):
            from alquiler_site.config_reto import STOCK_MINIMO_PELICULA
            errors = []
            if STOCK_MINIMO_PELICULA < 2:
                errors.append(
                    Error(
                        'El STOCK_MINIMO_PELICULA está configurado muy bajo.',
                        hint='Aumenta el stock mínimo en config_reto.py a al menos 2.',
                        obj='config_reto',
                        id='tienda.E001',
                    )
                )
            return errors
