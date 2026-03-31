from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

from alquiler_site.config_reto import PREFIJO_SLUG_OBLIGATORIO


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    email = models.EmailField(blank=True, null=True, unique=True)
    telefono = models.CharField(max_length=30, blank=True)

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Pelicula(models.Model):
    titulo = models.CharField(max_length=200)
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1900)], verbose_name="Año")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="peliculas")
    precio_alquiler = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])
    disponible = models.BooleanField(default=True)
    slug = models.SlugField(max_length=250, unique=True, blank=True, null=True)

    class Meta:
        ordering = ["titulo", "anio"]
        unique_together = [("titulo", "anio")]

    def __str__(self) -> str:
        return f"{self.titulo} ({self.anio})"

    def clean(self):
        # Reto #22: Validar que el título no sea vacío tras strip()
        if self.titulo and not self.titulo.strip():
            raise ValidationError({"titulo": "El título no puede estar compuesto solo por espacios en blanco."})
        super().clean()

    def save(self, *args, **kwargs):
        self.full_clean()
        
        # Guardar precio anterior para el historial (Reto #77)
        es_nuevo = self.pk is None
        if not es_nuevo:
            old_instance = Pelicula.objects.get(pk=self.pk)
            old_precio = old_instance.precio_alquiler
        else:
            old_precio = None

        super().save(*args, **kwargs)

        # Registrar en historial si el precio cambió (Reto #77)
        if es_nuevo or old_precio != self.precio_alquiler:
            HistorialPrecioPelicula.objects.create(
                pelicula=self,
                precio=self.precio_alquiler,
                fecha_cambio=timezone.now()
            )


class HistorialPrecioPelicula(models.Model):
    # Reto #77: Registrar historial de cambios de precio
    pelicula = models.ForeignKey(Pelicula, on_delete=models.CASCADE, related_name="historial_precios")
    precio = models.DecimalField(max_digits=8, decimal_places=2)
    fecha_cambio = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-fecha_cambio"]

    def __str__(self):
        return f"{self.pelicula.titulo} - S/ {self.precio} ({self.fecha_cambio.date()})"


class Alquiler(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="alquileres")
    pelicula = models.ForeignKey(Pelicula, on_delete=models.PROTECT, related_name="alquileres")

    fecha_alquiler = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(blank=True, null=True)
    # Reto #5: Registrar fecha_pago cuando un alquiler pase a pagado
    fecha_pago = models.DateTimeField(blank=True, null=True)
    pagado = models.BooleanField(default=False)

    precio = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)

    class Meta:
        ordering = ["-fecha_alquiler", "-id"]
        unique_together = ["cliente", "pelicula", "fecha_alquiler"]

    def __str__(self) -> str:
        return f"Alquiler: {self.pelicula} - {self.cliente}"

    def marcar_pagado(self, fecha_devolucion=None) -> None:
        if fecha_devolucion is None:
            fecha_devolucion = timezone.localdate()

        self.pagado = True
        self.fecha_devolucion = fecha_devolucion
        self.fecha_pago = timezone.now() # Reto #5
        self.save(update_fields=["pagado", "fecha_devolucion", "fecha_pago"])

    def save(self, *args, **kwargs):
        if self.precio is None:
            self.precio = self.pelicula.precio_alquiler
        
        # Reto #5: Si se marca como pagado manualmente y no tiene fecha_pago
        if self.pagado and not self.fecha_pago:
            self.fecha_pago = timezone.now()
            
        super().save(*args, **kwargs)
