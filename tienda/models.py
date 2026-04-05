from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MinLengthValidator, MinValueValidator
from django.db import models
from django.utils import timezone
from django.utils.text import slugify

from alquiler_site.config_reto import PREFIJO_SLUG_OBLIGATORIO, STOCK_MINIMO_PELICULA


class Categoria(models.Model):
    nombre = models.CharField(max_length=80, unique=True)
    descripcion = models.TextField(blank=True)
    
    is_active = models.BooleanField(default=True, verbose_name="Activo")

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class MetodoPago(models.Model):
    # Reto #6: Modelo MetodoPago
    nombre = models.CharField(max_length=50, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Método de Pago"
        verbose_name_plural = "Métodos de Pago"

    def __str__(self):
        return self.nombre


class Cliente(models.Model):
    nombre = models.CharField(max_length=120)
    
    dni = models.CharField(
        max_length=8, 
        unique=True, 
        validators=[MinLengthValidator(8)],
        help_text="Ingrese los 8 dígitos del DNI",
        null=True,
        blank=True
    )
    email = models.EmailField(blank=True, null=True, unique=True)
    telefono = models.CharField(max_length=30, blank=True)

    is_active = models.BooleanField(default=True, verbose_name="Activo")

    class Meta:
        ordering = ["nombre"]

    def __str__(self) -> str:
        return self.nombre


class Pelicula(models.Model):
    titulo = models.CharField(max_length=200)
    anio = models.PositiveIntegerField(validators=[MinValueValidator(1900)], verbose_name="Año")
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="peliculas")
    precio_alquiler = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0"))])

    stock = models.PositiveIntegerField(default=10, help_text="Cantidad disponible en tienda")
    
    duracion_minutos = models.PositiveIntegerField(
        default=90, 
        validators=[MinValueValidator(1)],
        help_text="Duración en minutos"
    )
    
    director = models.CharField(max_length=120, blank=True, null=True)
    pais_origen = models.CharField(max_length=80, blank=True, null=True, verbose_name="País de origen")
    
    disponible = models.BooleanField(default=True)

    is_active = models.BooleanField(default=True, verbose_name="Activo")
    
    slug = models.SlugField(max_length=250, unique=True, blank=True, null=True)

    class Meta:
        ordering = ["titulo", "anio"]
        unique_together = [("titulo", "anio")]

    def __str__(self) -> str:
        return f"{self.titulo} ({self.anio})"

    def clean(self):
        
        if self.titulo and not self.titulo.strip():
            raise ValidationError({"titulo": "El título no puede estar compuesto solo por espacios en blanco."})
        super().clean()

    def save(self, *args, **kwargs):
    
        if not self.slug and self.titulo:
            slug_base = slugify(self.titulo)
            self.slug = f"{PREFIJO_SLUG_OBLIGATORIO}-{slug_base}"

        self.full_clean()
        
        
        es_nuevo = self.pk is None
        if not es_nuevo:
            old_instance = Pelicula.objects.get(pk=self.pk)
            old_precio = old_instance.precio_alquiler
        else:
            old_precio = None

        super().save(*args, **kwargs)

        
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
    ESTADO_CHOICES = [
        ("pendiente", "Pendiente"),
        ("pagado", "Pagado"),
        ("anulado", "Anulado"),
    ]

    cliente = models.ForeignKey(Cliente, on_delete=models.CASCADE, related_name="alquileres")
    pelicula = models.ForeignKey(Pelicula, on_delete=models.PROTECT, related_name="alquileres")
    # Reto #6: Asociación opcional a MetodoPago
    metodo_pago = models.ForeignKey(
        MetodoPago, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name="alquileres"
    )

    fecha_alquiler = models.DateField(default=timezone.localdate)
    fecha_devolucion = models.DateField(blank=True, null=True)
    # Reto #5: Registrar fecha_pago cuando un alquiler pase a pagado
    fecha_pago = models.DateTimeField(blank=True, null=True)
    pagado = models.BooleanField(default=False)
    # Reto #4: Estado con choices
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default="pendiente")
    # Reto #38: Borrado lógico
    is_active = models.BooleanField(default=True, verbose_name="Activo")

    precio = models.DecimalField(max_digits=8, decimal_places=2, blank=True, null=True)

    class Meta:
        ordering = ["-fecha_alquiler", "-id"]
        
        constraints = [
            models.UniqueConstraint(
                fields=["cliente", "pelicula", "fecha_alquiler"], 
                name="unique_alquiler_diario"
            )
        ]

    def __str__(self) -> str:
        return f"Alquiler: {self.pelicula} - {self.cliente} ({self.get_estado_display()})"

    def clean(self):
        
        if self.pk is None:
            if self.pelicula.stock <= STOCK_MINIMO_PELICULA:
                raise ValidationError(
                    f"No hay stock suficiente para alquilar '{self.pelicula.titulo}'. "
                    f"(Mínimo requerido: {STOCK_MINIMO_PELICULA + 1}, Actual: {self.pelicula.stock})"
                )
        
        
        if self.fecha_devolucion and self.fecha_alquiler:
            if self.fecha_devolucion < self.fecha_alquiler:
                raise ValidationError("La fecha de devolución no puede ser anterior a la fecha de alquiler.")
                
        super().clean()

    def marcar_pagado(self, fecha_devolucion=None) -> None:
        
        if self.pagado:
            return

        if fecha_devolucion is None:
            fecha_devolucion = timezone.localdate()

        self.pagado = True
        self.estado = "pagado" # Reto #4
        self.fecha_devolucion = fecha_devolucion
        self.fecha_pago = timezone.now() 
        self.save(update_fields=["pagado", "estado", "fecha_devolucion", "fecha_pago"])

    def save(self, *args, **kwargs):
        self.full_clean() 
        
        if self.precio is None:
            self.precio = self.pelicula.precio_alquiler
        
        
        if self.estado == "pagado":
            self.pagado = True
        elif self.estado == "anulado":
            self.pagado = False 

        
        if self.pagado and not self.fecha_pago:
            self.fecha_pago = timezone.now()
            self.estado = "pagado"
            
        super().save(*args, **kwargs)


class CierreCaja(models.Model):

    fecha = models.DateField(unique=True, default=timezone.localdate)
    total_ingresos = models.DecimalField(max_digits=12, decimal_places=2)
    cerrado_por = models.CharField(max_length=100)
    fecha_cierre = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Cierre {self.fecha} - Total: S/ {self.total_ingresos}"


class EventoDominio(models.Model):
    
    fecha = models.DateTimeField(auto_now_add=True)
    tipo_evento = models.CharField(max_length=100) 
    descripcion = models.TextField()
    usuario = models.CharField(max_length=100, blank=True, null=True)

    class Meta:
        verbose_name = "Evento de Dominio"
        verbose_name_plural = "Eventos de Dominio"
        ordering = ["-fecha"]

    def __str__(self):
        return f"{self.tipo_evento} - {self.fecha.strftime('%d/%m/%Y %H:%M')}"
