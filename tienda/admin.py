from django.contrib import admin, messages
from django.utils import timezone

from .models import Alquiler, Categoria, Cliente, HistorialPrecioPelicula, Pelicula


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "descripcion"]
    search_fields = ["nombre"]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nombre", "email", "telefono"]
    search_fields = ["nombre", "email"]


@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "anio", "categoria", "precio_alquiler"]
    list_filter = ["categoria", "anio"]
    search_fields = ["titulo"]


@admin.register(Alquiler)
class AlquilerAdmin(admin.ModelAdmin):
    list_display = ["fecha_alquiler", "cliente", "pelicula", "pagado", "precio", "fecha_devolucion", "fecha_pago"]
    list_filter = ["pagado", "fecha_alquiler", "fecha_devolucion"]
    search_fields = ["cliente__nombre", "pelicula__titulo"]
    actions = ["marcar_como_pagados"]

    @admin.action(description="Marcar alquileres seleccionados como PAGADOS")
    def marcar_como_pagados(self, request, queryset):
        # Reto #52: Acción personalizada en admin
        # Reto #76: Idempotencia simple (solo actuar sobre los no pagados)
        pendientes = queryset.filter(pagado=False)
        count = pendientes.count()
        
        if count > 0:
            for alquiler in pendientes:
                alquiler.marcar_pagado()
            self.message_user(request, f"{count} alquileres marcados como pagados.", messages.SUCCESS)
        else:
            self.message_user(request, "No había alquileres pendientes por pagar.", messages.WARNING)


@admin.register(HistorialPrecioPelicula)
class HistorialPrecioAdmin(admin.ModelAdmin):
    list_display = ["pelicula", "precio", "fecha_cambio"]
    list_filter = ["fecha_cambio", "pelicula"]
    readonly_fields = ["pelicula", "precio", "fecha_cambio"]
