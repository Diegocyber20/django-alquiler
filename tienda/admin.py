from django.contrib import admin, messages
from django.db.models import Sum
from django.utils import timezone
from .models import Alquiler, Categoria, Cliente, HistorialPrecioPelicula, Pelicula, MetodoPago, CierreCaja



class AlquilerInline(admin.TabularInline):
    model = Alquiler
    extra = 0
    fields = ["pelicula", "fecha_alquiler", "pagado", "precio"]
    readonly_fields = ["fecha_alquiler", "precio"]
    can_delete = False



@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ["nombre", "is_active", "descripcion"]
    list_filter = ["is_active"]
    search_fields = ["nombre"]


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ["nombre", "dni", "email", "total_gastado_display", "is_active"]
    search_fields = ["nombre", "dni", "email"]
    list_filter = ["is_active"]
    inlines = [AlquilerInline] 
    
    search_fields = ["nombre", "dni"] 


    @admin.display(description="Total Gastado (S/)")
    def total_gastado_display(self, obj):
        total = obj.alquileres.filter(pagado=True).aggregate(Sum("precio"))["precio__sum"] or 0
        return f"S/ {total:.2f}"


@admin.register(Pelicula)
class PeliculaAdmin(admin.ModelAdmin):
    list_display = ["titulo", "categoria", "anio", "precio_alquiler", "stock", "is_active"]
    list_filter = ["categoria", "anio", "is_active"]
    search_fields = ["titulo", "director"]
    prepopulated_fields = {"slug": ("titulo",)} 
    search_fields = ["titulo"]


@admin.register(Alquiler)
class AlquilerAdmin(admin.ModelAdmin):
    list_display = ["cliente", "pelicula", "fecha_alquiler", "pagado", "estado", "precio"]
    list_filter = ["pagado", "estado", "fecha_alquiler"] 
    search_fields = ["cliente__nombre", "pelicula__titulo"]
    autocomplete_fields = ["cliente", "pelicula"] 
    actions = ["marcar_como_pagados"]


    def get_readonly_fields(self, request, obj=None):
        if obj and obj.pagado:
            return ["cliente", "pelicula", "fecha_alquiler", "precio"]
        return []

    
    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        if not request.user.is_superuser:
        
            pass
        return fields

    @admin.action(description="Marcar seleccionados como PAGADOS")
    def marcar_como_pagados(self, request, queryset):
        # Reto #52
        pendientes = queryset.filter(pagado=False)
        for alq in pendientes:
            alq.marcar_pagado()
        self.message_user(request, f"{pendientes.count()} alquileres pagados.", messages.SUCCESS)


@admin.register(MetodoPago)
class MetodoPagoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "activo"]


@admin.register(CierreCaja)
class CierreCajaAdmin(admin.ModelAdmin):
    list_display = ["fecha", "total_ingresos", "cerrado_por", "fecha_cierre"]
    readonly_fields = ["fecha", "total_ingresos", "cerrado_por", "fecha_cierre"]


@admin.register(HistorialPrecioPelicula)
class HistorialPrecioAdmin(admin.ModelAdmin):
    list_display = ["pelicula", "precio", "fecha_cambio"]
    readonly_fields = ["pelicula", "precio", "fecha_cambio"]
