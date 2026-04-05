from __future__ import annotations

import datetime
from decimal import Decimal
from django import forms
from django.utils import timezone
from alquiler_site.config_reto import PRECIO_MINIMO_ALQUILER, LIMITE_ALQUILERES_PENDIENTES
from .models import Alquiler, Categoria, Cliente, Pelicula


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion"]
        help_texts = {
            "nombre": "Ejemplo: Acción, Comedia, Terror",
            "descripcion": "Breve descripción de la categoría"
        }


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "dni", "email", "telefono"]
        help_texts = {
            "nombre": "Nombre completo del cliente",
            "dni": "DNI de 8 dígitos",
            "email": "Correo electrónico de contacto"
        }


class PeliculaForm(forms.ModelForm):
    class Meta:
        model = Pelicula
        fields = ["titulo", "anio", "categoria", "precio_alquiler", "stock", "duracion_minutos", "director", "pais_origen", "disponible"]
        help_texts = {
            "titulo": "Título original de la película",
            "anio": "Año de estreno (No mayor al actual)",
            "precio_alquiler": f"Precio por alquiler (Mínimo: S/ {PRECIO_MINIMO_ALQUILER})",
            "stock": "Unidades disponibles en inventario",
            "disponible": "Marcar si la película está apta para alquiler"
        }

    def clean_anio(self):
        
        anio = self.cleaned_data.get("anio")
        anio_actual = timezone.localdate().year
        if anio and anio > anio_actual:
            raise forms.ValidationError(f"El año no puede ser mayor al actual ({anio_actual}).")
        return anio

    def clean_precio_alquiler(self):
        
        precio = self.cleaned_data.get("precio_alquiler")
        if precio and precio < Decimal(str(PRECIO_MINIMO_ALQUILER)):
            raise forms.ValidationError(f"El precio mínimo de alquiler debe ser S/ {PRECIO_MINIMO_ALQUILER}.")
        return precio


class AlquilerCreateForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = ["cliente", "pelicula", "metodo_pago"]
        help_texts = {
            "cliente": "Seleccione el cliente que alquila",
            "pelicula": "Película a alquilar (Sujeto a stock disponible)",
            "metodo_pago": "Método de pago (Si se paga al momento)"
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        self.fields["pelicula"].queryset = Pelicula.objects.filter(disponible=True)

    def clean_cliente(self):
    
        cliente = self.cleaned_data.get("cliente")
        if cliente:
            pendientes = Alquiler.objects.filter(cliente=cliente, pagado=False).count()
            if pendientes >= LIMITE_ALQUILERES_PENDIENTES:
                raise forms.ValidationError(
                    f"El cliente {cliente.nombre} ya tiene {pendientes} alquileres pendientes. "
                    f"(Límite: {LIMITE_ALQUILERES_PENDIENTES})"
                )
        return cliente


class MarcarPagadoForm(forms.ModelForm):
    
    class Meta:
        model = Alquiler
        fields = ["fecha_devolucion", "metodo_pago"]
        widgets = {
            "fecha_devolucion": forms.DateInput(attrs={"type": "date"})
        }

    def clean(self):
        cleaned_data = super().clean()
        fecha_devolucion = cleaned_data.get("fecha_devolucion")
        
        if self.instance and fecha_devolucion:
            if fecha_devolucion < self.instance.fecha_alquiler:
                raise forms.ValidationError("La fecha de devolución no puede ser anterior a la de alquiler.")
        return cleaned_data


class BusquedaAlquilerForm(forms.Form):
    
    q = forms.CharField(required=False, label="Buscar por Cliente/Película")
    desde = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, widget=forms.DateInput(attrs={"type": "date"}))
    pagado = forms.ChoiceField(
        required=False, 
        choices=[("", "Todos"), ("1", "Pagados"), ("0", "Pendientes")]
    )


class CobroMasivoForm(forms.Form):

    alquileres_ids = forms.CharField(
        widget=forms.HiddenInput(), 
        help_text="Lista de IDs separados por coma"
    )
    metodo_pago = forms.ModelChoiceField(queryset=Categoria.objects.none(), required=True) 

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import MetodoPago
        self.fields["metodo_pago"].queryset = MetodoPago.objects.filter(activo=True)


class ActualizarPreciosCategoriaForm(forms.Form):
    
    categoria = forms.ModelChoiceField(queryset=Categoria.objects.all(), required=True)
    operacion = forms.ChoiceField(choices=[("porcentaje", "Porcentaje (%)"), ("monto", "Monto Fijo (S/)")])
    valor = forms.DecimalField(max_digits=8, decimal_places=2, help_text="Ej: 10 para 10% o S/ 10.00")


class SimularVentasForm(forms.Form):
    numero_ventas = forms.IntegerField(min_value=1, max_value=200, label="Cantidad de ventas a simular")
    desde = forms.DateField(required=False, label="Desde (opcional)", widget=forms.DateInput(attrs={"type": "date"}))
    hasta = forms.DateField(required=False, label="Hasta (opcional)", widget=forms.DateInput(attrs={"type": "date"}))
    precio_min = forms.DecimalField(min_value=0, max_digits=8, decimal_places=2, label="Precio mínimo (S/)", initial=5.00)
    precio_max = forms.DecimalField(min_value=0, max_digits=8, decimal_places=2, label="Precio máximo (S/)", initial=15.00)

    def clean(self):
        cleaned = super().clean()
        desde = cleaned.get("desde")
        hasta = cleaned.get("hasta")
        p_min = cleaned.get("precio_min")
        p_max = cleaned.get("precio_max")

        if desde and hasta and desde > hasta:
            raise forms.ValidationError("La fecha 'Desde' no puede ser posterior a 'Hasta'.")

        if p_min and p_max and p_min > p_max:
            raise forms.ValidationError("El precio mínimo no puede ser mayor al máximo.")

        if not desde and not hasta:
            today = datetime.date.today()
            cleaned["desde"] = today
            cleaned["hasta"] = today

        return cleaned

