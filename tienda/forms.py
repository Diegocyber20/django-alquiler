from __future__ import annotations

import datetime

from django import forms

from .models import Alquiler, Categoria, Cliente, Pelicula


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = Categoria
        fields = ["nombre", "descripcion"]


class ClienteForm(forms.ModelForm):
    class Meta:
        model = Cliente
        fields = ["nombre", "email", "telefono"]


class PeliculaForm(forms.ModelForm):
    class Meta:
        model = Pelicula
        fields = ["titulo", "anio", "categoria", "precio_alquiler", "disponible"]


class AlquilerCreateForm(forms.ModelForm):
    class Meta:
        model = Alquiler
        fields = ["cliente", "pelicula"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["pelicula"].queryset = Pelicula.objects.filter(disponible=True)

    def clean(self):
        cleaned_data = super().clean()
        cliente = cleaned_data.get("cliente")
        pelicula = cleaned_data.get("pelicula")
        fecha_hoy = datetime.date.today()

        if cliente and pelicula:
            exists = Alquiler.objects.filter(
                cliente=cliente,
                pelicula=pelicula,
                fecha_alquiler=fecha_hoy
            ).exists()
            if exists:
                raise forms.ValidationError("Este cliente ya ha alquilado esta película el día de hoy.")

        return cleaned_data


class MarcarPagadoForm(forms.Form):
    fecha_devolucion = forms.DateField(
        required=False,
        label="Fecha de devolución (opcional)",
        widget=forms.DateInput(attrs={"type": "date"}),
    )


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

        # Si no se manda rango, usaremos la fecha de hoy.
        if not desde and not hasta:
            today = datetime.date.today()
            cleaned["desde"] = today
            cleaned["hasta"] = today

        return cleaned

